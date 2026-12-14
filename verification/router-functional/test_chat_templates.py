#!/usr/bin/env python3
"""Only explicitly approved, pinned templates may override the embedded ones."""
from __future__ import annotations

import configparser
import hashlib
from pathlib import Path
import unittest

jinja2 = None
try:
    import jinja2 as _jinja2
    jinja2 = _jinja2
except ImportError:                                             # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "config/chat-templates"
# Project only the checked-in absolute preset paths onto a relocated checkout.
LEGACY_TEMPLATE_DIR = Path("/home/typhoon/git/frankenstein-llm/config/chat-templates")

# No external templates remain after Qwen3 and Qwen2.5 FIM retirement.
# New entries require pinned bytes and matching rendering tests.
EXPECTED: dict[str, str] = {}
LOCAL_OVERRIDES: dict[str, str] = {}

TOOLS = [{"type": "function", "function": {
    "name": "lookup_ticket",
    "parameters": {"type": "object",
                   "properties": {"ticket_id": {"type": "integer"}}}}}]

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


def render(name: str, **context) -> str:
    """Render one template the way llama.cpp would, with its raise_exception global."""
    path = checkout_template(TEMPLATES / name, name)
    environment = jinja2.Environment(loader=jinja2.BaseLoader(),
                                     undefined=jinja2.ChainableUndefined)

    def raise_exception(message):                               # pragma: no cover
        raise RuntimeError(message)

    environment.globals["raise_exception"] = raise_exception
    return environment.from_string(path.read_text()).render(**context)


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


if __name__ == "__main__":
    unittest.main()
