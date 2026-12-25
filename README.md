# ovos-translate-server-plugin

<!-- agent-hint
covers: what the two plugins do, how to install them, the config block, a Python example
source: ovos_translate_server_plugin/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) plugin translates text and detects the language of a text. It sends each request over HTTP to an [ovos-translate-server](https://github.com/OpenVoiceOS/ovos-translate-server). The server does the work, and this plugin is the client.

With no `host` key, the plugin sends your text to [public community servers](docs/servers.md#public-servers). Set `host` to your own server to choose where the text goes.

The package holds two plugins:

| Entry point | Group | Class | Job |
| :--- | :--- | :--- | :--- |
| `ovos-translate-plugin-server` | `opm.lang.translate` | `OVOSTranslateServer` | translates text |
| `ovos-lang-detector-plugin-server` | `opm.lang.detect` | `OVOSLangDetectServer` | detects the language of a text |

The default `mycroft.conf` of [ovos-config](https://github.com/OpenVoiceOS/ovos-config) selects both plugins. Components such as [ovos-bidirectional-translation-plugin](https://github.com/OpenVoiceOS/ovos-bidirectional-translation-plugin) use the selected plugins.

## Install

```bash
uv pip install --prerelease=allow ovos-translate-server-plugin
```

The flag is necessary because release 0.0.5, the stable release on PyPI, sets no request timeout and has no `timeout` key.

Run the command in the environment that runs OpenVoiceOS. Then restart OpenVoiceOS. The plugin needs a network connection to a server.

## Configuration

Put this block in `mycroft.conf`, for example `~/.config/mycroft/mycroft.conf`. The `host` value is the address of your own server. Port 9686 is the default port of ovos-translate-server.

```json
{
  "language": {
    "translation_module": "ovos-translate-plugin-server",
    "detection_module": "ovos-lang-detector-plugin-server",
    "ovos-translate-plugin-server": {
      "host": "http://localhost:9686",
      "timeout": 5,
      "skip_detection": false
    },
    "ovos-lang-detector-plugin-server": {
      "host": "http://localhost:9686",
      "timeout": 5
    }
  }
}
```

| Key | Plugin | Default | Effect |
| :--- | :--- | :--- | :--- |
| `host` | both | none | A URL or a list of URLs. With no value, the plugin uses its public server list. |
| `timeout` | both | `5` | The number of seconds that one request waits for a server. |
| `skip_detection` | translation | `false` | With `true`, a call with no source language sends no detection request. The server finds the source language. |

- Each plugin reads its own section. A `host` in the translation section does not change the detection plugin.
- The plugin tries a list of hosts in the written order. The next host gets the request when a host fails.
- Write each URL with no slash at the end.
- The default `mycroft.conf` names a fallback module for each plugin. OpenVoiceOS uses the fallback only when it cannot load the plugin. A server failure does not start it.

The text goes into the URL of a `GET` request, with these limits:

- The plugin replaces each `/` in the text with `-`.
- The plugin does not encode `?` or `#`. In a URL, `?` starts the query string and `#` starts the fragment. The server does not get these characters, or the text after them, as part of the text.

See [issue #39](https://github.com/OpenVoiceOS/ovos-translate-server-plugin/issues/39).

## Example

This example calls the two classes directly. It needs a server at the `host` address, and the server decides what each call returns.

```python
from ovos_translate_server_plugin import OVOSLangDetectServer, OVOSTranslateServer

config = {"host": "http://localhost:9686"}

detector = OVOSLangDetectServer(config=config)
# GET http://localhost:9686/detect/olá mundo
print(detector.detect("olá mundo"))

translator = OVOSTranslateServer(config=config)
# GET http://localhost:9686/translate/pt/en/olá mundo
print(translator.translate("olá mundo", target="en", source="pt"))
```

Always give `target`. A call to `translate()` with no `target` raises `AttributeError`. See [issue #40](https://github.com/OpenVoiceOS/ovos-translate-server-plugin/issues/40).

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Servers and requests](docs/servers.md) | The requests that the plugin sends, the public servers, and what happens when a server fails |
| [Use from Python](docs/python.md) | The classes, their methods and their errors |
| [OVOS technical manual: translation plugins](https://openvoiceos.github.io/beta-technical-manual/translation-plugins/) | The other translation and detection plugins of OpenVoiceOS |

## License

[Apache-2.0](LICENSE)
