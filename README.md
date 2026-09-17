# ragidx

Keyword index over a directory of Markdown notes, stored in SQLite. Build once, then run
top-k lookups from the command line without a server or external service.

## Quick start

```
python -m ragidx.cli build notes/ --db idx.db
python -m ragidx.cli query "proxyjump bastion" --db idx.db --top 3
```

Requires Python 3.10+ and nothing outside the standard library.

## Commands

| Command | Purpose |
| --- | --- |
| `build <dir>` | Index every `.md` file under `<dir>` and write the index to `--db`. |
| `query <text>` | Score documents for the query terms and print the top `--top` hits. |
| `stats` | Print the document count for an existing index. |

## Flags

| Flag | Default | Applies to | Meaning |
| --- | --- | --- | --- |
| `--db` | `idx.db` | all | SQLite file used for the index. |
| `--top` | `5` | `query` | Number of hits to print. |
| `--min-score` | `0.0` | `query` | Drop hits scoring at or below this value. |
| `--rebuild` | off | `build` | Clear the existing index before indexing. |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Command finished. |
| `1` | Notes directory or index file missing. |
| `2` | Bad arguments, for example `--top` below 1. |

## Sample output

```
$ python -m ragidx.cli query "hostname bastion" --db idx.db --top 2
0.4187  ssh/hosts.md  Bastion hostnames
0.2031  ssh/proxy.md  ProxyJump chains
```

Scores weight term frequency by inverse document frequency, so rare tokens such as
`proxyjump` outrank common ones such as `host`.

## Tests

```
python -m unittest discover -s tests -v
```
