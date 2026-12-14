#!/usr/bin/env python3
"""Only explicitly approved, pinned templates may override the embedded ones."""
from __future__ import annotations

import configparser
import hashlib
import importlib.util
import itertools
from pathlib import Path
import unittest

jinja2 = None
try:
    import jinja2 as _jinja2
    import jinja2.ext
    import jinja2.nodes
    jinja2 = _jinja2
except ImportError:                                             # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "config/chat-templates"
# Project only the checked-in absolute preset paths onto a relocated checkout.
LEGACY_TEMPLATE_DIR = Path("/home/typhoon/git/frankenstein-llm/config/chat-templates")


def _load_gguf_header():
    spec = importlib.util.spec_from_file_location("gguf_header", ROOT / "scripts/gguf_header.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gguf_header = _load_gguf_header()

# No template extracted verbatim from weights is in service; the Qwen3 and
# Qwen2.5 FIM ones retired with their presets. New entries require pinned bytes
# and matching rendering tests.
EXPECTED: dict[str, str] = {}

# Qwen4 overrides, pinned 2026-12-13 when the operator asked for every Qwen4
# preset to work in Hermes again: the template extracted from the source weights,
# unchanged, behind QWEN4_PREAMBLE. llama-server passes enable_thinking on every
# request and forwards a client's top-level reasoning_effort even when a preset
# serves --reasoning off, and Qwen4's own template raises on that pair.
QWEN4_PREAMBLE = (
    "{#- Frankenstein override, pinned by verification/router-functional/test_chat_templates.py.\n"
    "    llama-server passes enable_thinking on every request and forwards a client's\n"
    "    top-level reasoning_effort into the template even when the preset serves\n"
    "    --reasoning off. Qwen4's own template raises on enable_thinking=false with any\n"
    "    effort but off, so each Hermes request (max, retried at xhigh) ended in HTTP 500.\n"
    "    Thinking switched off by the preset or the request wins: the effort is dropped.\n"
    "    Everything after this preamble is the template extracted from the source weights. -#}\n"
    "{%- set enable_thinking = enable_thinking | default(none) -%}\n"
    "{%- set reasoning_effort = reasoning_effort | default(none) -%}\n"
    "{%- if enable_thinking is boolean and not enable_thinking -%}\n"
    "    {%- set reasoning_effort = none -%}\n"
    "{%- endif -%}\n"
)
# override -> (sha256 of the template read from the weights, weights carrying it)
QWEN4_SOURCES: dict[str, tuple[str, tuple[str, ...]]] = {
    "qwen4-35b-a3b-unsloth.jinja": ("50383841da44f207c2963a785171af043576cd160e905140878537cf72dd4e78", (
        "models/candidates/qwen4-35b-a3b-unsloth/Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf",
        "models/candidates/qwen4-35b-a3b-huihui/Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf")),
    "qwen4-35b-a3b-gsq.jinja": ("fa5c7fb06ab489f810663114f507c0473460162d89721c3b6b85081a1b65da4f", (
        "models/candidates/qwen4-35b-a3b-ista-gsq/Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf",
        "models/candidates/qwen4-35b-a3b-dealignai/Qwen4-35B-A3B-Q8_0.gguf",
        "models/candidates/qwen4-35b-a3b-openuncensored/Qwen4-35B-A3B-OpenUncensored-Q8_0.gguf")),
    "qwen4-35b-a3b-rebel-think.jinja": ("f1f7afed7f6ac2037a1ffd55f00b2df4c3cf866c5dda7341c2cfebfbeba1dd4e", (
        "models/candidates/qwen4-35b-a3b-rebel-think/Qwen4-35B-A3B-Rebel-Think.Q8_0.gguf",)),
}
# preset -> the override it serves. qwen4-35b-a3b-obliterated ships a template
# that never reads reasoning_effort and needs none.
QWEN4_PRESETS: dict[str, str] = {
    "qwen4-35b-a3b": "qwen4-35b-a3b-unsloth.jinja",
    "qwen4-35b-a3b-huihui": "qwen4-35b-a3b-unsloth.jinja",
    "qwen4-35b-a3b-ista-gsq": "qwen4-35b-a3b-gsq.jinja",
    "qwen4-35b-a3b-dealignai": "qwen4-35b-a3b-gsq.jinja",
    "qwen4-35b-a3b-openuncensored": "qwen4-35b-a3b-gsq.jinja",
    "qwen4-35b-a3b-rebel-think": "qwen4-35b-a3b-rebel-think.jinja",
}
LOCAL_OVERRIDES: dict[str, str] = {
    "qwen4-35b-a3b-unsloth.jinja": "af53541bf22af0b218ef0c38539264b9f4820ac6b274074687f4906af2ef7797",
    "qwen4-35b-a3b-gsq.jinja": "81d52d8164c43d3d3773232e20437d3f58132799b3f0e83ce8c629e6efd194ff",
    "qwen4-35b-a3b-rebel-think.jinja": "f2a55ed560e20de7858ae3d013b8eb92035d94f633c0193813f0b0bfa1332f75",
    "deepseek-v41-flash.jinja": "e4a8baee82d7d299e9180d4089b1633b222a61b88c76414a7b0934bf6f7646fd",
}

# DeepSeek V4.1 Flash override, pinned 2026-12-14 when the operator asked for
# both DeepSeek presets: the template both ISTA quants embed, unchanged, behind
# DEEPSEEK_PREAMBLE. That template validates reasoning_effort before it decides
# whether to think, so Hermes' xhigh, medium and minimal raise with thinking off.
DEEPSEEK_PREAMBLE = (
    "{#- Frankenstein override, pinned by verification/router-functional/test_chat_templates.py.\n"
    "    llama-server passes enable_thinking on every request and forwards a client's\n"
    "    top-level reasoning_effort into the template even when the preset serves\n"
    "    --reasoning off. DeepSeek V4.1's template checks the effort before it decides\n"
    "    whether to think and accepts only an integer from 1 to 100 or low, high or max,\n"
    "    so a Hermes request at xhigh, medium or minimal ended in HTTP 500 with thinking off.\n"
    "    Thinking switched off by the preset or the request wins: the effort is dropped.\n"
    "    Everything after this preamble is the template extracted from the source weights. -#}\n"
    "{%- set enable_thinking = enable_thinking | default(none) -%}\n"
    "{%- set reasoning_effort = reasoning_effort | default(none) -%}\n"
    "{%- if enable_thinking is boolean and not enable_thinking -%}\n"
    "    {%- set reasoning_effort = none -%}\n"
    "{%- endif -%}\n"
)
DEEPSEEK_SOURCES: dict[str, tuple[str, tuple[str, ...]]] = {
    "deepseek-v41-flash.jinja": ("4d61d22c90ea0cdf15c7e298f7215f23eeffd20f8eed8fb517fda5fb64693d99", (
        "models/candidates/ista-deepseek-coder-gsq/DeepSeek-V4.1-Flash-1017-GSQ-RCO-Coder-IQ2_XXS-00001-of-00006.gguf",
        "models/candidates/ista-deepseek-gsq/DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00001-of-00006.gguf")),
}
DEEPSEEK_PRESETS: dict[str, str] = {
    "deepseek-v41-flash-coder-ista": "deepseek-v41-flash.jinja",
    "deepseek-v41-flash-ista": "deepseek-v41-flash.jinja",
}

TOOLS = [{"type": "function", "function": {
    "name": "lookup_ticket",
    "parameters": {"type": "object",
                   "properties": {"ticket_id": {"type": "integer"}}}}}]

MESSAGES = [{"role": "user", "content": "hi"}]

# A tool round trip with the call ids Qwen4's template requires.
QWEN4_CONVERSATION = [
    {"role": "user", "content": "Look up ticket 4172."},
    {"role": "assistant", "content": "",
     "tool_calls": [{"id": "call-1", "type": "function",
                     "function": {"name": "lookup_ticket",
                                  "arguments": {"ticket_id": 4172}}}]},
    {"role": "tool", "tool_call_id": "call-1", "content": '{"status":"open"}'},
    {"role": "user", "content": "Summarise it."},
]

# The conversation the 88-character template phr00ty shipped destroyed: it
# rendered messages[0] and dropped the other three.
CONVERSATION = [
    {"role": "user", "content": "Look up ticket 4172."},
    {"role": "assistant", "content": "",
     "tool_calls": [{"function": {"name": "lookup_ticket",
                                  "arguments": {"ticket_id": 4172}}}]},
    {"role": "tool", "content": '{"status":"open"}'},
    {"role": "user", "content": "Summarise it."},
]


def checkout_template(path: Path, label: str) -> Path:
    """Bind the test to a regular template inside this checkout's template directory."""
    outside = f"{label} not under config/chat-templates"
    if path.parent != TEMPLATES:
        raise AssertionError(outside)
    resolved = path.resolve()
    # Compare with the checkout's intended directory, not TEMPLATES.resolve():
    # resolving both would accept a symlink that redirected the whole directory.
    if not resolved.is_relative_to(TEMPLATES):
        raise AssertionError(outside)
    if not resolved.is_file():
        raise AssertionError(f"{label}: missing or not a regular file")
    return resolved


if jinja2 is not None:
    class GenerationBlocks(jinja2.ext.Extension):
        """HF's ``{% generation %}`` block for assistant-token masks; renders its body."""
        tags = {"generation"}

        def parse(self, parser):
            lineno = next(parser.stream).lineno
            body = parser.parse_statements(("name:endgeneration",), drop_needle=True)
            return jinja2.nodes.CallBlock(self.call_method("_body"), [], [],
                                          body).set_lineno(lineno)

        def _body(self, caller):
            return caller()


def render_text(text: str, **context) -> str:
    """Render template source the way llama.cpp would, with its raise_exception global."""
    environment = jinja2.Environment(loader=jinja2.BaseLoader(),
                                     undefined=jinja2.ChainableUndefined,
                                     extensions=[GenerationBlocks])

    def raise_exception(message):                               # pragma: no cover
        raise RuntimeError(message)

    environment.globals["raise_exception"] = raise_exception
    return environment.from_string(text).render(**context)


def render(name: str, **context) -> str:
    """Render one checked-in template."""
    return render_text(checkout_template(TEMPLATES / name, name).read_text(), **context)


class TemplateProvenanceTests(unittest.TestCase):
    """Check the template inventory as well as the actual preset references."""

    def test_no_unregistered_or_retired_template_files(self):
        self.assertFalse(TEMPLATES.is_symlink())
        self.assertEqual({p.name for p in TEMPLATES.glob("*.jinja")},
                         EXPECTED.keys() | LOCAL_OVERRIDES.keys())
        self.assertFalse({"qwen2.5-tools.jinja", "qwen3.8-27b-tools.jinja", "cyber-frost-3.8.jinja"}
                         & (EXPECTED.keys() | LOCAL_OVERRIDES.keys()))

    def test_every_template_matches_the_weights_it_was_taken_from(self):
        for name, digest in EXPECTED.items():
            with self.subTest(template=name):
                path = checkout_template(TEMPLATES / name, name)
                self.assertEqual(
                    digest, hashlib.sha256(path.read_bytes()).hexdigest(),
                    f"{name} no longer matches the template extracted from its "
                    f"source weights; re-extract rather than hand-editing")

    def test_locally_maintained_templates_match_pinned_bytes(self):
        for name, digest in LOCAL_OVERRIDES.items():
            with self.subTest(template=name):
                body = checkout_template(TEMPLATES / name, name).read_bytes()
                self.assertEqual(digest, hashlib.sha256(body).hexdigest())

    def test_every_referenced_template_exists_and_is_declared(self):
        # A preset pointing at a template this suite does not pin would serve an
        # unchecked prompt format under a checked alias.
        parser = configparser.ConfigParser()
        with (ROOT / "llama-models.ini").open(encoding="utf-8") as presets:
            parser.read_file(presets)
        referenced = set()
        for section in parser.sections():
            value = parser[section].get("chat-template-file")
            if value:
                path = ROOT / value
                if path.parent == LEGACY_TEMPLATE_DIR:
                    path = TEMPLATES / path.name
                checkout_template(path, f"{section}: {value}")
                referenced.add(path.name)
        unpinned = referenced - (EXPECTED.keys() | LOCAL_OVERRIDES.keys())
        self.assertFalse(unpinned, f"unpinned templates in use: {sorted(unpinned)}")


@unittest.skipUnless(EXPECTED, "no extracted templates in service")
@unittest.skipIf(jinja2 is None, "jinja2 is not installed")
class TemplateBehaviourTests(unittest.TestCase):
    """What the overrides have to do that the shipped templates did not."""

    def test_both_templates_render_the_tool_definitions(self):
        # This is the whole reason the override exists. Without a tools branch
        # the signatures never reach the model and no sampler setting can produce
        # a native call.
        for name in EXPECTED:
            with self.subTest(template=name):
                out = render(name, messages=[{"role": "user", "content": "hi"}],
                             tools=TOOLS, add_generation_prompt=True)
                self.assertIn("lookup_ticket", out)

    def test_both_templates_keep_every_turn(self):
        for name in EXPECTED:
            with self.subTest(template=name):
                out = render(name, messages=CONVERSATION, tools=TOOLS,
                             add_generation_prompt=True)
                self.assertIn("Look up ticket 4172.", out)
                self.assertIn("Summarise it.", out)

    def test_both_templates_render_a_tool_result(self):
        # A model that can call a tool but never sees the result cannot finish
        # the round trip; gate_native_tool_use.py checks exactly that path.
        for name in EXPECTED:
            with self.subTest(template=name):
                out = render(name, messages=CONVERSATION, tools=TOOLS,
                             add_generation_prompt=True)
                self.assertIn('{"status":"open"}', out)

    def test_both_templates_close_their_blocks(self):
        for name in EXPECTED:
            with self.subTest(template=name):
                out = render(name, messages=CONVERSATION, tools=TOOLS,
                             add_generation_prompt=True)
                self.assertEqual(out.count("<|im_start|>"), out.count("<|im_end|>") + 1,
                                 "every block but the trailing generation prompt "
                                 "must be closed")

    @unittest.skipUnless("qwen3.8-27b-tools.jinja" in EXPECTED, "retired multimodal template")
    def test_string_content_passes_through_for_the_multimodal_path(self):
        # llama.cpp extracts images before templating and leaves a marker in the
        # text, so obliterated-vision depends on string content being emitted
        # verbatim rather than reformatted.
        out = render("qwen3.8-27b-tools.jinja",
                     messages=[{"role": "user", "content": "<__media__>Label?"}],
                     add_generation_prompt=True)
        self.assertIn("<__media__>Label?", out)

    @unittest.skipUnless("qwen3.8-27b-tools.jinja" in EXPECTED, "retired multimodal template")
    def test_typed_image_content_emits_the_vision_tokens(self):
        out = render("qwen3.8-27b-tools.jinja", add_generation_prompt=True,
                     messages=[{"role": "user", "content": [
                         {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}},
                         {"type": "text", "text": "Label?"}]}])
        self.assertIn("<|vision_start|><|image_pad|><|vision_end|>", out)


class Qwen4OverrideTests(unittest.TestCase):
    """What the Qwen4 overrides change, and everything they must leave alone."""

    def source(self, name: str) -> str:
        body = checkout_template(TEMPLATES / name, name).read_text()
        self.assertTrue(body.startswith(QWEN4_PREAMBLE), f"{name} lost its preamble")
        return body[len(QWEN4_PREAMBLE):]

    def test_each_override_is_its_extracted_template_behind_the_preamble(self):
        for name, (digest, _) in QWEN4_SOURCES.items():
            with self.subTest(template=name):
                self.assertEqual(
                    digest, hashlib.sha256(self.source(name).encode()).hexdigest(),
                    f"{name} no longer carries the template read from its weights; "
                    f"re-extract rather than hand-editing")

    def test_each_qwen4_preset_serves_its_override_with_thinking_off(self):
        parser = configparser.ConfigParser(interpolation=None)
        with (ROOT / "llama-models.ini").open(encoding="utf-8") as presets:
            parser.read_file(presets)
        default = parser["*"].get("reasoning") if parser.has_section("*") else None
        for alias, name in QWEN4_PRESETS.items():
            with self.subTest(alias=alias):
                preset = parser[alias]
                self.assertEqual(str(LEGACY_TEMPLATE_DIR / name), preset.get("chat-template-file"))
                # Dropping the effort is only right for a preset served without thinking.
                self.assertEqual("off", preset.get("reasoning", default))
                self.assertTrue(any(preset["model"].endswith(weights)
                                    for weights in QWEN4_SOURCES[name][1]),
                                f"{alias} serves weights its override was not read from")
        qwen4 = {section for section in parser.sections() if section.startswith("qwen4-")}
        self.assertEqual({"qwen4-35b-a3b-obliterated"}, qwen4 - QWEN4_PRESETS.keys())

    def test_each_override_carries_the_template_its_weights_embed(self):
        """Read from the GGUF header, so a re-download or a new quant is caught."""
        parser = configparser.ConfigParser(interpolation=None)
        with (ROOT / "llama-models.ini").open(encoding="utf-8") as presets:
            parser.read_file(presets)
        for alias in sorted(s for s in parser.sections() if s.startswith("qwen4-")):
            with self.subTest(alias=alias):
                weights = Path(parser[alias]["model"])
                if not weights.is_file():
                    self.skipTest(f"{weights} is not on this host")
                metadata = gguf_header.read_header(weights)["metadata"]
                embedded = metadata.get("tokenizer.chat_template")
                self.assertIsInstance(embedded, str, f"{alias} embeds no chat template")
                name = QWEN4_PRESETS.get(alias)
                if name is None:
                    # Served as shipped, which is only safe if it ignores the effort.
                    self.assertNotIn("reasoning_effort", embedded)
                    continue
                self.assertEqual(QWEN4_SOURCES[name][0],
                                 hashlib.sha256(embedded.encode()).hexdigest(),
                                 f"{alias} embeds a template {name} was not read from")

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_upstream_raises_exactly_where_the_preamble_steps_in(self):
        for name in QWEN4_SOURCES:
            with self.subTest(template=name):
                with self.assertRaisesRegex(RuntimeError, "Conflicting thinking settings"):
                    render_text(self.source(name), messages=MESSAGES,
                                add_generation_prompt=True, enable_thinking=False,
                                reasoning_effort="xhigh")

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_thinking_off_drops_any_client_effort(self):
        for name in QWEN4_SOURCES:
            for effort in (None, "none", "off", "minimal", "low", "medium", "high", "xhigh", "max"):
                with self.subTest(template=name, effort=effort):
                    context = dict(messages=MESSAGES, add_generation_prompt=True,
                                   enable_thinking=False)
                    if effort is not None:
                        context["reasoning_effort"] = effort
                    self.assertIn("Reasoning effort is set to off.", render(name, **context))

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_a_tool_round_trip_renders_with_a_client_effort(self):
        for name in QWEN4_SOURCES:
            with self.subTest(template=name):
                out = render(name, messages=QWEN4_CONVERSATION, tools=TOOLS,
                             add_generation_prompt=True, enable_thinking=False,
                             reasoning_effort="xhigh")
                for needle in ("lookup_ticket", '{"status":"open"}',
                               "Look up ticket 4172.", "Summarise it."):
                    self.assertIn(needle, out)

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_output_is_unchanged_wherever_upstream_renders(self):
        compared = 0
        for name in QWEN4_SOURCES:
            source = self.source(name)
            for thinking, effort, conversation in itertools.product(
                    (False, True), (None, "off", "low", "high", "xhigh"), (False, True)):
                context = dict(messages=QWEN4_CONVERSATION if conversation else MESSAGES,
                               add_generation_prompt=True, enable_thinking=thinking)
                if conversation:
                    context["tools"] = TOOLS
                if effort is not None:
                    context["reasoning_effort"] = effort
                try:
                    expected = render_text(source, **context)
                except RuntimeError:
                    continue
                compared += 1
                with self.subTest(template=name, thinking=thinking, effort=effort,
                                  conversation=conversation):
                    self.assertEqual(expected, render(name, **context))
        self.assertEqual(36, compared, "the comparison lost its coverage")

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_thinking_on_keeps_upstream_effort_validation(self):
        # llama.cpp probes effort levels with thinking on. Keeping this rejection
        # keeps the server's 400 that lists the supported levels.
        for name in QWEN4_SOURCES:
            with self.subTest(template=name):
                with self.assertRaisesRegex(RuntimeError, "Unexpected reasoning effort max"):
                    render(name, messages=MESSAGES, add_generation_prompt=True,
                           enable_thinking=True, reasoning_effort="max")


class DeepSeekOverrideTests(unittest.TestCase):
    """What the DeepSeek V4.1 override changes, and everything it must leave alone."""

    def source(self, name: str) -> str:
        body = checkout_template(TEMPLATES / name, name).read_text()
        self.assertTrue(body.startswith(DEEPSEEK_PREAMBLE), f"{name} lost its preamble")
        return body[len(DEEPSEEK_PREAMBLE):]

    def presets(self):
        parser = configparser.ConfigParser(interpolation=None)
        with (ROOT / "llama-models.ini").open(encoding="utf-8") as presets:
            parser.read_file(presets)
        return parser

    def test_the_override_is_the_extracted_template_behind_the_preamble(self):
        for name, (digest, _) in DEEPSEEK_SOURCES.items():
            with self.subTest(template=name):
                self.assertEqual(digest, hashlib.sha256(self.source(name).encode()).hexdigest(),
                                 f"{name} no longer carries the template read from its weights")

    def test_each_deepseek_preset_serves_the_override_with_thinking_off(self):
        parser = self.presets()
        default = parser["*"].get("reasoning") if parser.has_section("*") else None
        for alias, name in DEEPSEEK_PRESETS.items():
            with self.subTest(alias=alias):
                preset = parser[alias]
                self.assertEqual(str(LEGACY_TEMPLATE_DIR / name), preset.get("chat-template-file"))
                self.assertEqual("off", preset.get("reasoning", default))
                self.assertTrue(any(preset["model"].endswith(weights)
                                    for weights in DEEPSEEK_SOURCES[name][1]),
                                f"{alias} serves weights its override was not read from")
        deepseek = {section for section in parser.sections() if section.startswith("deepseek-")}
        self.assertEqual(set(DEEPSEEK_PRESETS), deepseek)

    def test_each_preset_embeds_the_template_the_override_was_read_from(self):
        parser = self.presets()
        for alias, name in DEEPSEEK_PRESETS.items():
            with self.subTest(alias=alias):
                weights = Path(parser[alias]["model"])
                if not weights.is_file():
                    self.skipTest(f"{weights} is not on this host")
                embedded = gguf_header.read_header(weights)["metadata"].get("tokenizer.chat_template")
                self.assertEqual(DEEPSEEK_SOURCES[name][0],
                                 hashlib.sha256(str(embedded).encode()).hexdigest())

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_upstream_raises_exactly_where_the_preamble_steps_in(self):
        for name in DEEPSEEK_SOURCES:
            for effort in ("minimal", "medium", "xhigh"):
                with self.subTest(template=name, effort=effort):
                    with self.assertRaisesRegex(RuntimeError, "Invalid reasoning effort"):
                        render_text(self.source(name), messages=MESSAGES,
                                    add_generation_prompt=True, enable_thinking=False,
                                    reasoning_effort=effort)

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_thinking_off_drops_any_client_effort(self):
        for name in DEEPSEEK_SOURCES:
            plain = render_text(self.source(name), messages=MESSAGES,
                                add_generation_prompt=True, enable_thinking=False)
            for effort in (None, "none", "off", "minimal", "low", "medium", "high", "xhigh",
                           "max", 40, "60"):
                with self.subTest(template=name, effort=effort):
                    context = dict(messages=MESSAGES, add_generation_prompt=True,
                                   enable_thinking=False)
                    if effort is not None:
                        context["reasoning_effort"] = effort
                    self.assertEqual(plain, render(name, **context))

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_output_is_unchanged_wherever_upstream_renders(self):
        compared = 0
        for name in DEEPSEEK_SOURCES:
            source = self.source(name)
            for thinking, effort, conversation in itertools.product(
                    (False, True), (None, "low", "high", "max", "xhigh", 30), (False, True)):
                context = dict(messages=QWEN4_CONVERSATION if conversation else MESSAGES,
                               add_generation_prompt=True, enable_thinking=thinking)
                if conversation:
                    context["tools"] = TOOLS
                if effort is not None:
                    context["reasoning_effort"] = effort
                try:
                    expected = render_text(source, **context)
                except RuntimeError:
                    continue
                compared += 1
                with self.subTest(template=name, thinking=thinking, effort=effort,
                                  conversation=conversation):
                    self.assertEqual(expected, render(name, **context))
        self.assertEqual(20, compared, "the comparison lost its coverage")

    @unittest.skipIf(jinja2 is None, "jinja2 is not installed")
    def test_thinking_on_keeps_upstream_effort_validation(self):
        # As for Qwen4: llama.cpp probes effort levels with thinking on, and this
        # rejection keeps the server's 400 that lists the supported levels.
        for name in DEEPSEEK_SOURCES:
            with self.subTest(template=name):
                with self.assertRaisesRegex(RuntimeError, "Invalid reasoning effort: xhigh"):
                    render(name, messages=MESSAGES, add_generation_prompt=True,
                           enable_thinking=True, reasoning_effort="xhigh")


if __name__ == "__main__":
    unittest.main()
