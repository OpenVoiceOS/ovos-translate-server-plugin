# Servers and requests

<!-- agent-hint
covers: the HTTP requests, the public server lists, failover, errors, reply formats, a server of your own
source: ovos_translate_server_plugin/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: ../README.md, python.md
-->

This page tells you where the plugin sends your text and what it does with the reply. Use it to choose a server and to find the cause of a failed request.

## Requests

Each request is an HTTP `GET`. `<host>` is one URL of the server list.

| Call | Request |
| :--- | :--- |
| `detect(text)` | `GET <host>/detect/{text}` |
| `detect_probs(text)` | `GET <host>/classify/{text}` |
| `translate()` with a source language | `GET <host>/translate/{source}/{target}/{text}` |
| `translate()` with no source language, first request | `GET <host>/detect/{text}` |
| `translate()` with no source language and `skip_detection` | `GET <host>/translate/{target}/{text}` |

After the detection request, `translate()` sends the translation request to the same server, with the detected language as the source.

```mermaid
flowchart TD
    A["translate(text, target, source)"] --> B{source given?}
    B -- yes --> T["GET /translate/{source}/{target}/{text}"]
    B -- no --> C{skip_detection?}
    C -- no --> D["GET /detect/{text}"]
    D --> T
    C -- yes --> E["GET /translate/{target}/{text}"]
```

## Public servers

With no `host` key, the plugin uses a fixed list. It puts the list in a random order for each call, which spreads the load. The text leaves your device.

| Server | Translation | Detection |
| :--- | :--- | :--- |
| `https://nllb.tigregotico.pt` | yes | yes |
| `https://translator.smartgic.io/nllb` | yes | yes |
| `https://ovosnllb.ziggyai.online` | yes | no |

The detection request inside `translate()` uses the translation list.

The lists are for servers that run `ovos-translate-plugin-nllb` for translation and `ovos-lang-detector-fasttext-plugin` for detection. The plugin does not check what a server runs.

## When a server fails

With a `host` list, the plugin tries the servers in the written order.

| Event | What the plugin does |
| :--- | :--- |
| A reply with status 500 or higher | Tries the next server |
| A reply with status 400 or 422 | Raises `ServerRequestError` and tries no other server |
| A different error status, for example 401, 404 or 429 | Tries the next server |
| No reply in `timeout` seconds | Tries the next server |
| A different error, for example a refused connection | Writes the error to the log and tries the next server |
| No server is left | Raises `RuntimeError` with the message `All OVOS Translate servers are down!` |

A status 400 or 422 means that the request is wrong, for example an unsupported language. The error message has the status and the `detail` field of the reply, for example `400: Invalid target language: zz`. When the reply has no `detail` field, the message has the reply body instead.

`timeout` applies to each request. A `translate()` call with detection sends two requests to one server.

## Replies

Some releases of ovos-translate-server reply to `/detect` and `/translate` with plain text. Other releases reply with a JSON string. The plugin reads both. For a JSON list, it takes the first item.

For `detect_probs()`, the plugin returns the JSON value of the reply.

## Your own server

Install and start [ovos-translate-server](https://openvoiceos.github.io/beta-technical-manual/translate-server/), then set `host` in both plugin sections.

Start the server with a detection plugin (`--detect-engine`). Without one, the server can detect a language only when its translation plugin can.

---
[Home](index.md) · [Next →](python.md)
