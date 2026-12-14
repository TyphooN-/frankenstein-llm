//! End-to-end checks of `frankenctl model aux` against a stand-in `hermes`.
//!
//! Each test builds a tiny repository root (two presets and the serving
//! config), a Hermes home with the default profile and two named profiles, and
//! a Python stand-in for `hermes` that keeps each profile's `auxiliary` block
//! as JSON and logs every invocation. Nothing reads or writes the real Hermes
//! home.

use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::{Duration, Instant};

use serde_json::{json, Value};

const BIN: &str = env!("CARGO_BIN_EXE_frankenctl");

/// The `hermes` stand-in: `[-p PROFILE] config get --json auxiliary` and
/// `[-p PROFILE] config set auxiliary.TASK.FIELD VALUE`, nothing else.
const FAKE_HERMES: &str = r#"#!/usr/bin/env python3
import json, os, sys, time
state = os.environ['FAKE_HERMES_STATE']
argv = sys.argv[1:]
args, profile = argv, 'default'
if argv[:1] == ['-p']:
    profile, args = argv[1], argv[2:]
with open(os.path.join(state, 'calls.log'), 'a') as log:
    log.write(json.dumps({'profile': profile, 'argv': argv}) + '\n')
if os.environ.get('FAKE_HERMES_READ_STDIN'):
    sys.stdin.read()
if os.environ.get('FAKE_HERMES_SLEEP'):
    time.sleep(float(os.environ['FAKE_HERMES_SLEEP']))
path = os.path.join(state, profile + '.json')
aux = json.load(open(path)) if os.path.exists(path) else {}
if args == ['config', 'get', '--json', 'auxiliary']:
    print(json.dumps(aux))
    sys.exit(0)
if len(args) == 4 and args[:2] == ['config', 'set']:
    section, task, field = args[2].split('.')
    if profile not in os.environ.get('FAKE_HERMES_IGNORE_SET', '').split(','):
        aux.setdefault(task, {})[field] = args[3]
        with open(path, 'w') as f:
            json.dump(aux, f)
    print('Set ' + args[2] + ' = ' + args[3])
    sys.exit(0)
print('unexpected arguments: ' + ' '.join(argv), file=sys.stderr)
sys.exit(2)
"#;

/// A disposable directory under a canonical temp root, removed on drop.
struct Scratch(PathBuf);

impl Scratch {
    fn new(tag: &str) -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let root = std::env::temp_dir().canonicalize().expect("temp dir");
        let dir = root.join(format!(
            "frankenctl-model-aux-{tag}-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&dir).expect("create scratch dir");
        Self(dir)
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

struct Call {
    profile: String,
    argv: Vec<String>,
}

impl Call {
    fn is_set(&self) -> bool {
        self.args()
            .starts_with(&["config".to_string(), "set".to_string()])
    }

    /// The arguments after any `-p PROFILE`.
    fn args(&self) -> &[String] {
        if self.argv.first().map(String::as_str) == Some("-p") {
            &self.argv[2..]
        } else {
            &self.argv
        }
    }
}

struct Fixture {
    scratch: Scratch,
}

impl Fixture {
    /// Presets `qwen-a` and `qwen-b`; the router at 127.0.0.1:8080. The
    /// default profile routes `title_generation` (still on the retired
    /// `heretic`) and `local_helper` here and leaves `vision` unset; `omh-tui`
    /// routes `title_generation` here through `localhost`; `documents` sends
    /// its `title_generation` to a hosted API.
    fn new(tag: &str) -> Self {
        let fx = Self {
            scratch: Scratch::new(tag),
        };
        fs::create_dir_all(fx.root().join("config")).unwrap();
        fs::write(
            fx.root().join("llama-models.ini"),
            "[*]\nctx-size = 4096\n\n[qwen-a]\nmodel = /m/a.gguf\n\n[qwen-b]\nmodel = /m/b.gguf\n",
        )
        .unwrap();
        fs::write(
            fx.root().join("config/serving.json"),
            "{\"host\": \"127.0.0.1\", \"port\": 8080}\n",
        )
        .unwrap();
        for profile in ["", "profiles/omh-tui", "profiles/documents"] {
            let dir = fx.home().join(profile);
            fs::create_dir_all(&dir).unwrap();
            fs::write(dir.join("config.yaml"), "").unwrap();
        }
        // A directory without config.yaml is not a profile.
        fs::create_dir_all(fx.home().join("profiles/half-made")).unwrap();
        fs::create_dir_all(fx.state()).unwrap();
        fs::write(fx.fake(), FAKE_HERMES).unwrap();
        fs::set_permissions(fx.fake(), fs::Permissions::from_mode(0o755)).unwrap();
        fx.write_aux(
            "default",
            json!({
                "title_generation": {"model": "heretic", "base_url": "http://127.0.0.1:8080"},
                "local_helper": {"model": "qwen-a", "base_url": "http://127.0.0.1:8080/v1/"},
                "vision": {"model": "", "base_url": ""}
            }),
        );
        fx.write_aux(
            "omh-tui",
            json!({"title_generation": {"model": "qwen-a", "base_url": "http://localhost:8080"}}),
        );
        fx.write_aux(
            "documents",
            json!({"title_generation": {"model": "gpt-x", "base_url": "https://api.example.com/v1"}}),
        );
        fx
    }

    fn root(&self) -> PathBuf {
        self.scratch.0.join("repo")
    }

    fn home(&self) -> PathBuf {
        self.scratch.0.join("hermes-home")
    }

    fn state(&self) -> PathBuf {
        self.scratch.0.join("state")
    }

    fn fake(&self) -> PathBuf {
        self.scratch.0.join("hermes")
    }

    fn write_aux(&self, profile: &str, aux: Value) {
        fs::write(
            self.state().join(format!("{profile}.json")),
            aux.to_string(),
        )
        .unwrap();
    }

    fn aux(&self, profile: &str) -> Value {
        let path: &Path = &self.state().join(format!("{profile}.json"));
        serde_json::from_str(&fs::read_to_string(path).unwrap()).unwrap()
    }

    fn calls(&self) -> Vec<Call> {
        let log = fs::read_to_string(self.state().join("calls.log")).unwrap_or_default();
        log.lines()
            .map(|line| {
                let v: Value = serde_json::from_str(line).unwrap();
                Call {
                    profile: v["profile"].as_str().unwrap().to_string(),
                    argv: v["argv"]
                        .as_array()
                        .unwrap()
                        .iter()
                        .map(|a| a.as_str().unwrap().to_string())
                        .collect(),
                }
            })
            .collect()
    }

    fn command(&self, args: &[&str]) -> Command {
        let mut command = Command::new(BIN);
        command
            .arg("--root")
            .arg(self.root())
            .args(args)
            .env("FRANKENCTL_HERMES", self.fake())
            .env("HERMES_HOME", self.home())
            .env("FAKE_HERMES_STATE", self.state())
            .env_remove("FRANKENCTL_HERMES_TIMEOUT_SECS")
            .env_remove("FAKE_HERMES_IGNORE_SET")
            .env_remove("FAKE_HERMES_READ_STDIN")
            .env_remove("FAKE_HERMES_SLEEP");
        command
    }

    fn run(&self, args: &[&str]) -> Output {
        self.command(args).output().expect("run frankenctl")
    }
}

fn text(bytes: &[u8]) -> String {
    String::from_utf8_lossy(bytes).into_owned()
}

#[test]
fn show_lists_router_served_tasks_and_fails_on_an_alias_the_router_does_not_serve() {
    let fx = Fixture::new("show");
    let out = fx.run(&["model", "aux"]);
    let (stdout, stderr) = (text(&out.stdout), text(&out.stderr));
    assert!(!out.status.success(), "{stdout}{stderr}");
    assert!(
        stdout.lines().any(|l| l.starts_with("default")
            && l.contains("title_generation")
            && l.contains("heretic")
            && l.contains("not served")),
        "{stdout}"
    );
    assert!(
        stdout.lines().any(|l| l.starts_with("default")
            && l.contains("local_helper")
            && l.contains("qwen-a")
            && !l.contains("not served")),
        "{stdout}"
    );
    assert!(
        stdout
            .lines()
            .any(|l| l.starts_with("omh-tui") && l.contains("qwen-a")),
        "{stdout}"
    );
    assert!(
        !stdout.contains("gpt-x"),
        "a hosted task is not listed: {stdout}"
    );
    assert!(
        !stdout.contains("vision"),
        "an unrouted task is not listed: {stdout}"
    );
    assert!(stderr.contains("does not serve"), "{stderr}");
    let calls = fx.calls();
    assert_eq!(calls.len(), 3, "one read per profile");
    assert!(calls
        .iter()
        .all(|c| c.args() == ["config", "get", "--json", "auxiliary"]));
}

#[test]
fn set_moves_every_router_served_task_in_every_profile_and_reads_it_back() {
    let fx = Fixture::new("set");
    let out = fx.run(&["model", "aux", "qwen-b"]);
    assert!(
        out.status.success(),
        "{}{}",
        text(&out.stdout),
        text(&out.stderr)
    );

    assert_eq!(fx.aux("default")["title_generation"]["model"], "qwen-b");
    assert_eq!(fx.aux("default")["local_helper"]["model"], "qwen-b");
    assert_eq!(
        fx.aux("default")["vision"]["model"],
        "",
        "unrouted task untouched"
    );
    assert_eq!(fx.aux("omh-tui")["title_generation"]["model"], "qwen-b");
    assert_eq!(
        fx.aux("documents")["title_generation"]["model"],
        "gpt-x",
        "hosted task untouched"
    );

    let calls = fx.calls();
    let sets: Vec<&Call> = calls.iter().filter(|c| c.is_set()).collect();
    assert_eq!(sets.len(), 3, "one set per router-served task");
    for set in &sets {
        assert!(set.args()[2].ends_with(".model"), "{:?}", set.argv);
        assert_eq!(set.args()[3], "qwen-b");
        if set.profile == "default" {
            assert_ne!(set.argv[0], "-p", "the default profile takes no -p");
        } else {
            assert_eq!(set.argv[..2], ["-p", set.profile.as_str()]);
        }
    }

    let again = fx.run(&["model", "aux"]);
    assert!(
        again.status.success(),
        "{}{}",
        text(&again.stdout),
        text(&again.stderr)
    );
    assert!(text(&again.stdout).contains("qwen-b"));
}

#[test]
fn set_refuses_an_alias_the_router_does_not_serve_before_touching_hermes() {
    let fx = Fixture::new("refuse");
    let out = fx.run(&["model", "aux", "heretic"]);
    let stderr = text(&out.stderr);
    assert!(!out.status.success());
    assert!(
        stderr.contains("heretic") && stderr.contains("qwen-a") && stderr.contains("qwen-b"),
        "{stderr}"
    );
    assert!(fx.calls().is_empty(), "nothing was read or written");
}

#[test]
fn set_fails_when_hermes_does_not_keep_the_value() {
    let fx = Fixture::new("readback");
    let out = fx
        .command(&["model", "aux", "qwen-b"])
        .env("FAKE_HERMES_IGNORE_SET", "omh-tui")
        .output()
        .unwrap();
    let stderr = text(&out.stderr);
    assert!(!out.status.success(), "{stderr}");
    assert!(
        stderr.contains("omh-tui") && stderr.contains("title_generation"),
        "{stderr}"
    );
}

#[test]
fn profile_option_limits_the_change_to_the_named_profiles() {
    let fx = Fixture::new("profile");
    let out = fx.run(&["model", "aux", "qwen-b", "--profile", "omh-tui"]);
    assert!(
        out.status.success(),
        "{}{}",
        text(&out.stdout),
        text(&out.stderr)
    );
    assert_eq!(fx.aux("omh-tui")["title_generation"]["model"], "qwen-b");
    assert_eq!(fx.aux("default")["title_generation"]["model"], "heretic");
    assert!(fx.calls().iter().all(|c| c.profile == "omh-tui"));
}

#[test]
fn hermes_runs_without_a_stdin_so_a_prompt_cannot_hang_it() {
    let fx = Fixture::new("stdin");
    let mut child = fx
        .command(&["model", "aux"])
        .env("FAKE_HERMES_READ_STDIN", "1")
        .env("FRANKENCTL_HERMES_TIMEOUT_SECS", "20")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    // Held open until frankenctl exits: a hermes that inherited it would wait.
    let held_open = child.stdin.take();
    let started = Instant::now();
    let out = child.wait_with_output().unwrap();
    drop(held_open);
    let stderr = text(&out.stderr);
    assert!(started.elapsed() < Duration::from_secs(15), "{stderr}");
    assert!(!stderr.contains("timed out"), "{stderr}");
    assert_eq!(fx.calls().len(), 3);
}

#[test]
fn a_hermes_call_that_hangs_is_killed_at_the_timeout() {
    let fx = Fixture::new("timeout");
    let started = Instant::now();
    let out = fx
        .command(&["model", "aux"])
        .env("FAKE_HERMES_SLEEP", "30")
        .env("FRANKENCTL_HERMES_TIMEOUT_SECS", "1")
        .output()
        .unwrap();
    let stderr = text(&out.stderr);
    assert!(started.elapsed() < Duration::from_secs(10), "{stderr}");
    assert!(!out.status.success());
    assert!(stderr.contains("timed out"), "{stderr}");
}
