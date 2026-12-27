# Tests

The CI (`.github/workflows/ci.yml`) runs all of them at every push and pull
request. To run them yourself, from the repository's folder:

```sh
ruff check .                                        # the code
python3 -m unittest tests/test_static.py            # metadata, themes, SVG files
python3 tools/update_translations.py --check        # translations (needs Qt's lrelease)
docker run --rm -v "$PWD:/plugin:ro" qgis/qgis:4.4 /plugin/tests/run_in_qgis.sh
```

The last one starts a real QGIS on a virtual screen, in a temporary profile,
and takes a few minutes. Without Docker, `tests/run_in_qgis.sh` uses the
`qgis` and `xvfb-run` of the machine (Linux).

A test marked `expectedFailure` covers a defect still to be fixed. Once the
defect is fixed it is reported as an "unexpected success": remove the marker
in the same change.
