//! The model of every Hermes auxiliary task this router serves.
//!
//! Hermes keeps its auxiliary tasks (title generation, profile descriptions,
//! the local helper and others) in each profile's `config.yaml`. `frankenctl
//! model aux` reads and writes them only through Hermes's own
//! `hermes [-p PROFILE] config get --json auxiliary` and `config set`, so it
//! never edits YAML by hand. It touches only tasks whose `base_url` is this
//! router: a task served elsewhere keeps its model.
//!
//! `hermes` runs with no stdin, because an interactive prompt would otherwise
//! wait forever, and with a timeout: `FRANKENCTL_HERMES_TIMEOUT_SECS`, else 60
//! seconds. `FRANKENCTL_HERMES` names the program, else `hermes` on `PATH`.

use std::collections::{BTreeMap, BTreeSet};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

use serde_json::Value;

/// The profile Hermes uses when no `-p` is given.
pub const DEFAULT_PROFILE: &str = "default";

const DEFAULT_TIMEOUT: Duration = Duration::from_secs(60);

/// How to run `hermes`.
pub struct Hermes {
    program: PathBuf,
    timeout: Duration,
}

impl Hermes {
    /// `FRANKENCTL_HERMES` (default `hermes`), with the timeout from
    /// `FRANKENCTL_HERMES_TIMEOUT_SECS` (default 60 seconds).
    pub fn from_env() -> Self {
        let program = std::env::var_os("FRANKENCTL_HERMES")
            .map(PathBuf::from)
            .unwrap_or_else(|| PathBuf::from("hermes"));
        let timeout = std::env::var("FRANKENCTL_HERMES_TIMEOUT_SECS")
            .ok()
            .and_then(|secs| secs.trim().parse::<u64>().ok())
            .filter(|&secs| secs > 0)
            .map(Duration::from_secs)
            .unwrap_or(DEFAULT_TIMEOUT);
        Self { program, timeout }
    }

    /// The `auxiliary` block of one profile, as Hermes resolves it.
    pub fn auxiliary(&self, profile: &str) -> Result<BTreeMap<String, Value>, String> {
        let args = ["config", "get", "--json", "auxiliary"];
        let stdout = self.run(profile, &args)?;
        match parse_json(&stdout) {
            Some(Value::Object(map)) => Ok(map.into_iter().collect()),
            Some(_) => Err(format!(
                "{} printed JSON that is not an object",
                self.describe(profile, &args)
            )),
            None => Err(format!(
                "{} did not print JSON",
                self.describe(profile, &args)
            )),
        }
    }

    /// Set `auxiliary.TASK.model` in one profile.
    pub fn set_model(&self, profile: &str, task: &str, alias: &str) -> Result<(), String> {
        let key = format!("auxiliary.{task}.model");
        self.run(profile, &["config", "set", &key, alias])
            .map(|_| ())
    }

    fn describe(&self, profile: &str, args: &[&str]) -> String {
        let mut words = vec![self.program.display().to_string()];
        if profile != DEFAULT_PROFILE {
            words.push("-p".to_string());
            words.push(profile.to_string());
        }
        words.extend(args.iter().map(|arg| arg.to_string()));
        words.join(" ")
    }

    /// Run `hermes [-p PROFILE] ARGS`; its stdout, or why it failed.
    fn run(&self, profile: &str, args: &[&str]) -> Result<String, String> {
        let shown = self.describe(profile, args);
        let mut command = Command::new(&self.program);
        if profile != DEFAULT_PROFILE {
            command.arg("-p").arg(profile);
        }
        command
            .args(args)
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());
        let mut child = command
            .spawn()
            .map_err(|error| format!("cannot run {shown}: {error}"))?;
        // Drain both pipes on their own threads so a full pipe cannot stall
        // the child while it is being waited for.
        let stdout = drain(child.stdout.take());
        let stderr = drain(child.stderr.take());
        let deadline = Instant::now() + self.timeout;
        let status = loop {
            match child.try_wait() {
                Ok(Some(status)) => break status,
                Ok(None) if Instant::now() >= deadline => {
                    let _ = child.kill();
                    let _ = child.wait();
                    return Err(format!(
                        "{shown} timed out after {} s",
                        self.timeout.as_secs()
                    ));
                }
                Ok(None) => std::thread::sleep(Duration::from_millis(20)),
                Err(error) => return Err(format!("cannot wait for {shown}: {error}")),
            }
        };
        let stdout = String::from_utf8_lossy(&stdout.join().unwrap_or_default()).into_owned();
        let stderr = String::from_utf8_lossy(&stderr.join().unwrap_or_default()).into_owned();
        if status.success() {
            return Ok(stdout);
        }
        let detail = first_line(&stderr)
            .or_else(|| first_line(&stdout))
            .unwrap_or("no output");
        Err(format!("{shown} failed ({status}): {detail}"))
    }
}

fn drain<R: Read + Send + 'static>(pipe: Option<R>) -> std::thread::JoinHandle<Vec<u8>> {
    std::thread::spawn(move || {
        let mut bytes = Vec::new();
        if let Some(mut pipe) = pipe {
            let _ = pipe.read_to_end(&mut bytes);
        }
        bytes
    })
}

fn first_line(text: &str) -> Option<&str> {
    text.lines().map(str::trim).find(|line| !line.is_empty())
}

/// The JSON document in `text`: all of it, or the span from its first `{` to
/// its last `}` when Hermes printed something around it.
fn parse_json(text: &str) -> Option<Value> {
    if let Ok(value) = serde_json::from_str(text.trim()) {
        return Some(value);
    }
    let start = text.find('{')?;
    let end = text.rfind('}')?;
    serde_json::from_str(text.get(start..=end)?).ok()
}

/// One Hermes auxiliary task this router serves.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AuxTask {
    pub profile: String,
    pub task: String,
    pub model: String,
}

/// The Hermes home: `HERMES_HOME`, else `~/.hermes`.
pub fn home() -> PathBuf {
    if let Some(home) = std::env::var_os("HERMES_HOME").filter(|home| !home.is_empty()) {
        return PathBuf::from(home);
    }
    let user = std::env::var_os("HOME")
        .map(PathBuf::from)
        .unwrap_or_default();
    user.join(".hermes")
}

/// The default profile when `home/config.yaml` exists, then every profile
/// under `home/profiles` that has a `config.yaml`, by name.
pub fn profiles(home: &Path) -> Vec<String> {
    let mut found = Vec::new();
    if home.join("config.yaml").is_file() {
        found.push(DEFAULT_PROFILE.to_string());
    }
    let mut named: Vec<String> = std::fs::read_dir(home.join("profiles"))
        .into_iter()
        .flatten()
        .flatten()
        .filter(|entry| entry.path().join("config.yaml").is_file())
        .filter_map(|entry| entry.file_name().into_string().ok())
        .collect();
    named.sort();
    found.extend(named);
    found
}

/// Whether `base_url` is the router at `router` (`scheme://host:port`). A
/// trailing slash or `/v1` does not matter, and `localhost` is 127.0.0.1.
pub fn same_router(base_url: &str, router: &str) -> bool {
    !base_url.trim().is_empty() && normalize(base_url) == normalize(router)
}

fn normalize(url: &str) -> String {
    let mut url = url.trim().trim_end_matches('/').to_ascii_lowercase();
    if let Some(stripped) = url.strip_suffix("/v1") {
        url = stripped.trim_end_matches('/').to_string();
    }
    url.replacen("://localhost", "://127.0.0.1", 1)
}

/// Every auxiliary task in `profiles` whose `base_url` is `router`: profiles
/// in the order given, tasks by name.
pub fn routed_tasks(
    hermes: &Hermes,
    profiles: &[String],
    router: &str,
) -> Result<Vec<AuxTask>, String> {
    let mut tasks = Vec::new();
    for profile in profiles {
        for (task, settings) in hermes.auxiliary(profile)? {
            let field = |name: &str| {
                settings
                    .get(name)
                    .and_then(Value::as_str)
                    .unwrap_or("")
                    .to_string()
            };
            if same_router(&field("base_url"), router) {
                tasks.push(AuxTask {
                    profile: profile.clone(),
                    task,
                    model: field("model"),
                });
            }
        }
    }
    Ok(tasks)
}

fn shown(model: &str) -> &str {
    if model.is_empty() {
        "(unset)"
    } else {
        model
    }
}

/// One line per task, marking every model the router does not serve; and how
/// many of those there are.
pub fn render(tasks: &[AuxTask], served: &BTreeSet<String>) -> (String, usize) {
    let profile_width = tasks.iter().map(|t| t.profile.len()).max().unwrap_or(0);
    let task_width = tasks.iter().map(|t| t.task.len()).max().unwrap_or(0);
    let mut out = String::new();
    let mut unserved = 0;
    for t in tasks {
        let mark = if served.contains(&t.model) {
            ""
        } else {
            unserved += 1;
            "  <- not served by this router"
        };
        out.push_str(&format!(
            "{:<profile_width$}  {:<task_width$}  {}{mark}\n",
            t.profile,
            t.task,
            shown(&t.model)
        ));
    }
    (out, unserved)
}

/// Point every task in `tasks` at `alias`, then read each changed profile
/// back. The caller has already checked that the router serves `alias`.
pub fn set_all(hermes: &Hermes, tasks: &[AuxTask], alias: &str) -> Result<String, String> {
    let mut out = String::new();
    let mut changed: BTreeSet<&str> = BTreeSet::new();
    for t in tasks {
        if t.model == alias {
            out.push_str(&format!("{} {}: already {alias}\n", t.profile, t.task));
            continue;
        }
        if let Err(error) = hermes.set_model(&t.profile, &t.task, alias) {
            let done = if out.is_empty() {
                String::new()
            } else {
                format!("; changed before it:\n{}", out.trim_end())
            };
            return Err(format!("{} {}: {error}{done}", t.profile, t.task));
        }
        changed.insert(&t.profile);
        out.push_str(&format!(
            "{} {}: {} -> {alias}\n",
            t.profile,
            t.task,
            shown(&t.model)
        ));
    }
    for profile in changed {
        let aux = hermes.auxiliary(profile)?;
        for t in tasks.iter().filter(|t| t.profile == profile) {
            let now = aux
                .get(&t.task)
                .and_then(|settings| settings.get("model"))
                .and_then(Value::as_str)
                .unwrap_or("");
            if now != alias {
                return Err(format!(
                    "{profile} {}: hermes reports {} after setting {alias}",
                    t.task,
                    shown(now)
                ));
            }
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    const ROUTER: &str = "http://127.0.0.1:8080";

    #[test]
    fn same_router_ignores_slashes_v1_and_localhost() {
        for url in [
            "http://127.0.0.1:8080",
            "http://127.0.0.1:8080/",
            "http://127.0.0.1:8080/v1",
            "http://127.0.0.1:8080/v1/",
            "http://localhost:8080",
            " HTTP://LOCALHOST:8080/v1 ",
        ] {
            assert!(same_router(url, ROUTER), "{url}");
        }
        for url in [
            "",
            "http://127.0.0.1:8081",
            "https://127.0.0.1:8080",
            "https://api.example.com/v1",
            "http://127.0.0.1:8080/v2",
        ] {
            assert!(!same_router(url, ROUTER), "{url}");
        }
    }

    #[test]
    fn render_marks_each_model_the_router_does_not_serve() {
        let task = |profile: &str, task: &str, model: &str| AuxTask {
            profile: profile.into(),
            task: task.into(),
            model: model.into(),
        };
        let tasks = [
            task("default", "title_generation", "heretic"),
            task("default", "local_helper", "qwen-a"),
            task("omh-tui", "title_generation", ""),
        ];
        let served = BTreeSet::from(["qwen-a".to_string()]);
        let (table, unserved) = render(&tasks, &served);
        assert_eq!(unserved, 2);
        let lines: Vec<&str> = table.lines().collect();
        assert!(lines[0].contains("heretic") && lines[0].contains("not served"));
        assert!(lines[1].contains("qwen-a") && !lines[1].contains("not served"));
        assert!(lines[2].contains("(unset)") && lines[2].contains("not served"));
    }

    #[test]
    fn parse_json_tolerates_text_around_the_object() {
        assert_eq!(
            parse_json("{\"a\": 1}\n"),
            Some(serde_json::json!({"a": 1}))
        );
        assert_eq!(
            parse_json("notice: something\n{\"a\": 1}\ntrailer\n"),
            Some(serde_json::json!({"a": 1}))
        );
        assert_eq!(parse_json("no json here"), None);
    }
}
