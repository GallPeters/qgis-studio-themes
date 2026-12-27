#!/bin/sh
# Run tests/qgis_suite.py in a real QGIS 4, without a screen:
#
#     tests/run_in_qgis.sh        (needs qgis and xvfb-run in the PATH)
#
# or, as the CI does, in one of QGIS's official images:
#
#     docker run --rm -v "$PWD:/plugin:ro" qgis/qgis:4.4 /plugin/tests/run_in_qgis.sh
#
# Everything happens in a temporary QGIS profile: yours is not touched.
# STUDIO_TEST_TIMEOUT: seconds before QGIS is stopped (default 900).
set -u

root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The plugin's folder must have the plugin's name, whatever the clone's.
plugins="$work/profiles/default/python/plugins"
mkdir -p "$plugins"
ln -s "$root" "$plugins/qgis_studio_themes"

# The plugin is on and a Studio theme chosen before QGIS starts, as in a
# user's second session.
mkdir -p "$work/profiles/default/QGIS"
cat > "$work/profiles/default/QGIS/QGIS4.ini" <<INI
[PythonPlugins]
qgis_studio_themes=true

[UI]
UITheme=Studio Pro Light

[locale]
overrideFlag=true
userLocale=fr
INI

export STUDIO_TEST_RESULT="$work/result"
export PYTHONDONTWRITEBYTECODE=1
# No session bus: QGIS would otherwise wait for ever on the system keyring's
# "choose a password" window (seen with QGIS 4.0).
export DBUS_SESSION_BUS_ADDRESS=disabled:
timeout --kill-after=10 "${STUDIO_TEST_TIMEOUT:-900}" \
    xvfb-run -a -s "-screen 0 1920x1080x24" \
    qgis --nologo --noversioncheck --profiles-path "$work" \
    --code "$root/tests/qgis_suite.py" > "$work/log" 2>&1
status=$?

# The suite writes its report to a file: QGIS's own output is long and its
# exit code says nothing about the tests.
if [ -f "$STUDIO_TEST_RESULT" ]; then
    cat "$STUDIO_TEST_RESULT"
    # The report's last line, written once every test has run.
    [ "$(tail -n 1 "$STUDIO_TEST_RESULT")" = "PASSED" ] && exit 0
fi
echo "--- The tests failed or did not finish (QGIS exit code $status). QGIS's output:"
tail -n 100 "$work/log"
exit 1
