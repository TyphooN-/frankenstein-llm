#!/usr/bin/env python3
"""Standalone serving for router or isolated presets. Preview by default."""
import argparse
import configparser
import json
from model_catalog import describe_width, listing_line, load_catalog, presets
import os
from pathlib import Path
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / 'upstream/llama.cpp/build/bin/llama-server'
ROUTER_PRESETS = ROOT / 'llama-models.ini'
SERVING_CONFIG = ROOT / 'config/serving.json'
BOOL_FLAGS = {'jinja': ('--jinja', '--no-jinja'),
              'embedding': ('--embedding', None), 'reranking': ('--reranking', None),
              'offline': ('--offline', None), 'webui': (None, '--no-webui'),
              'no-mmproj': ('--no-mmproj', None)}
ARTIFACT_KEYS = ('model', 'mmproj', 'model-draft')
VALUE_FLAGS = {*ARTIFACT_KEYS, 'presence-penalty', 'mmproj-device', 'ctx-size', 'gpu-layers', 'flash-attn',
               'cache-type-k', 'cache-type-v', 'parallel', 'device', 'tensor-split', 'fit',
               # --fit placement against per-card margins, and lazy weight mapping.
               'fit-target', 'lazy-mode',
               'reasoning', 'spec-type', 'spec-draft-n-max', 'temp', 'repeat-penalty',
               'min-p', 'top-p', 'top-k', 'batch-size', 'ubatch-size', 'pooling',
               'embd-normalize',
               # Tensor-to-buffer placement, e.g. keeping qwen4exp's n-gram table on CPU.
               'override-tensor',
               # Presets whose weights ship a chat template with no tools branch
               # override it from config/chat-templates/. Serving a preset here
               # with a different template than the router uses would make this
               # tool reproduce a different model, so the key has to be carried.
               'chat-template-file', 'chat-template-kwargs', 'load-mode'}


def validate_serving(serving):
    if not isinstance(serving, dict) or set(serving) != {'host', 'port'} or serving['host'] != '127.0.0.1':
        raise ValueError('serving config must contain only host=127.0.0.1 and port')
    if type(serving['port']) is not int or not 1024 <= serving['port'] <= 65535:
        raise ValueError('port must be an integer from 1024 to 65535')


def command(alias, values, serving, *, server_binary=None):
    validate_serving(serving)
    values = dict(values)
    require_server_binary = values.pop('require-server-binary', '0')
    if require_server_binary not in ('0', '1'):
        raise ValueError('require-server-binary must be 0 or 1')
    if require_server_binary == '1' and server_binary is None:
        raise ValueError('this isolated preset requires --server-binary')
    if set(values) - VALUE_FLAGS - set(BOOL_FLAGS):
        raise ValueError('unknown preset keys: ' + ', '.join(sorted(set(values) - VALUE_FLAGS - set(BOOL_FLAGS))))
    if 'fit' in values and values['fit'] not in ('on', 'off'):
        raise ValueError('fit must be on or off')
    if not values.get('model'):
        raise ValueError('model path is required')
    selected_binary = BINARY if server_binary is None else server_binary
    cmd = [str(selected_binary), '--host', serving['host'], '--port', str(serving['port']), '--alias', alias]
    for key, value in values.items():
        if key in BOOL_FLAGS:
            if value not in ('0', '1'):
                raise ValueError(f'{key} must be 0 or 1')
            flag = BOOL_FLAGS[key][0 if value == '1' else 1]
            if flag:
                cmd.append(flag)
        else:
            cmd.extend(['--' + key, value])
    return cmd


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('alias', nargs='?')
    p.add_argument('--list', action='store_true')
    p.add_argument('--details', action='store_true', help='include alias and artifact paths with --list')
    p.add_argument('--catalog', type=Path, default=ROOT / 'config/model-catalog.json')
    p.add_argument('--execute', action='store_true')
    p.add_argument('--presets', type=Path, default=ROUTER_PRESETS)
    p.add_argument('--server-binary', type=Path, help='local binary for an alternate preset and port')
    p.add_argument('--config', type=Path, default=SERVING_CONFIG)
    p.add_argument('--port', type=int)
    p.add_argument('--device', help='explicit device override; no automatic fallback')
    p.add_argument('--tensor-split', help='comma-separated llama-server proportions')
    p.add_argument('--ctx-size', type=int)
    a = p.parse_args(argv)
    try:
        server_binary = None
        if a.server_binary is not None:
            if a.list or a.presets.resolve() == ROUTER_PRESETS.resolve():
                raise ValueError('--server-binary requires an alternate --presets file and an alias')
            if a.port is None:
                raise ValueError('--server-binary requires an explicit --port')
            server_binary = a.server_binary.expanduser().resolve()
            if server_binary == BINARY.resolve():
                raise ValueError('--server-binary must differ from the pinned router binary')
        registry = presets(a.presets)
        if a.list:
            catalog = load_catalog(a.catalog)
            uncatalogued = sorted(set(registry) - set(catalog))
            if uncatalogued:
                raise ValueError('presets missing a source and purpose in the model '
                                 'catalog: ' + ', '.join(uncatalogued))
            width = describe_width(registry, catalog)
            for alias, preset in sorted(registry.items()):
                # Identity is the weight filename. The catalog source is only
                # where the bytes came from and the alias is only a handle, so
                # neither leads the line.
                print(listing_line(alias, preset, catalog, width))
                if a.details:
                    print(f"  source: {catalog[alias]['source']}")
                    print(f"  model: {preset['model']}")
                    for key, label in [('mmproj', 'projector'), ('model-draft', 'draft')]:
                        if preset.get(key):
                            print(f"  {label}: {preset[key]}")
            return 0
        if a.alias not in registry:
            raise ValueError('unknown alias; use --list')
        serving = json.loads(a.config.read_text())
        if server_binary is not None:
            validate_serving(serving)
            router_serving = serving if a.config == SERVING_CONFIG else json.loads(SERVING_CONFIG.read_text())
            validate_serving(router_serving)
            if a.port in (serving['port'], router_serving['port']):
                raise ValueError('--port must differ from the configured serving port with --server-binary')
        if a.port is not None:
            if not isinstance(serving, dict):
                raise ValueError('serving config must be a JSON object')
            serving['port'] = a.port
        values = registry[a.alias]
        if values.get('require-server-binary') == '1':
            if a.device is not None or a.tensor_split is not None:
                raise ValueError('device and tensor-split must come from the isolated preset')
            for key in ARTIFACT_KEYS:
                if values.get(key):
                    values[key] = str(ROOT / values[key])
        for key in ('device', 'tensor_split', 'ctx_size'):
            value = getattr(a, key)
            if value is not None:
                if key == 'ctx_size' and value <= 0:
                    raise ValueError('ctx-size must be positive')
                values[key.replace('_', '-')] = str(value)
        cmd = command(a.alias, values, serving, server_binary=server_binary)
        if not a.execute:
            print(json.dumps({'plan_only': True, 'alias': a.alias, 'command': cmd}, indent=2))
            return 0
        for key in ARTIFACT_KEYS:
            if key in values and not Path(values[key]).is_file():
                raise ValueError(f'missing {key}: {values[key]}')
        binary = Path(cmd[0])
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise ValueError(f'llama-server is not an executable file: {binary}')
        if server_binary is not None and BINARY.is_file() and binary.samefile(BINARY):
            raise ValueError('--server-binary must differ from the pinned router binary')
        with socket.socket() as probe:
            probe.bind((serving['host'], serving['port']))
        # Bind is advisory; the server still fails if another process wins the race.
        # Exec preserves direct signal handling and returns the actual server status.
        os.execv(cmd[0], cmd)
    except (OSError, ValueError, configparser.Error) as e:
        print(f'Serve refused: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
