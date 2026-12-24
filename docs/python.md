# Use from Python

<!-- agent-hint
covers: the two plugin classes, their methods, their errors, the plugin manager factories
source: ovos_translate_server_plugin/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: ../README.md, servers.md
-->

This page is for code that translates or detects text with these plugins.

## Load the configured plugins

The factories of [ovos-plugin-manager](https://github.com/OpenVoiceOS/ovos-plugin-manager) read the `language` section of `mycroft.conf` and create the selected plugins.

```python
from ovos_plugin_manager.language import OVOSLangDetectionFactory, OVOSLangTranslationFactory

detector = OVOSLangDetectionFactory.create()
translator = OVOSLangTranslationFactory.create()
```

To create a class directly, give it `config`, the dictionary of its plugin section. The keys are in the [configuration table](../README.md#configuration).

## OVOSTranslateServer

| Method | Result |
| :--- | :--- |
| `translate(text, target="", source="")` | The translation of `text`, as a string |
| `supported_translations(source_lang)` | An empty set |
| `get_servers()` | The list of server URLs for one call |

- `text` is one string. Use `translate_list()` for a list.
- `target` is necessary. A call with no `target` raises `AttributeError`. See [issue #40](https://github.com/OpenVoiceOS/ovos-translate-server-plugin/issues/40).
- With no `source`, the plugin asks the server to detect the language. With `skip_detection`, the server does that inside the translation request.
- `available_languages` is an empty set, because the plugin does not ask a server for its languages.

The base class of ovos-plugin-manager adds two methods for more than one text:

- `translate_list(data, lang_tgt, lang_src="en")`
- `translate_dict(data, lang_tgt, lang_src="en")`

Each method translates each string value of `data`, also in nested lists and dictionaries. The keys of a dictionary stay as they are. Both methods change `data` and return it. The source language is `en` when you give none.

## OVOSLangDetectServer

| Method | Result |
| :--- | :--- |
| `detect(text)` | The language code that the server gives |
| `detect_probs(text)` | The languages and their probabilities that the server gives, as a dictionary |
| `get_servers()` | The list of server URLs for one call |

`available_languages` is an empty set.

## Errors

| Error | Cause |
| :--- | :--- |
| `ServerRequestError` | A server replied with status 400 or 422. It is a subclass of `ValueError`. |
| `RuntimeError` | No server gave a usable reply. |

```python
from ovos_translate_server_plugin import OVOSTranslateServer, ServerRequestError

translator = OVOSTranslateServer(config={"host": "http://localhost:9686"})
try:
    print(translator.translate("hello", target="zz", source="en"))
except ServerRequestError as error:
    print(error)  # for example: 400: Invalid target language: zz
except RuntimeError as error:
    print(error)  # All OVOS Translate servers are down!
```

The server decides which languages it accepts, so the first message depends on the server.

---
[← Prev](servers.md) · [Home](index.md)
