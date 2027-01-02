#!/bin/bash
# Signs the unsigned Mac package of scripts/release.sh with a Developer ID, has
# Apple notarize it and puts the ticket into the app. Runs on a Mac, by hand or
# in the release workflow.
#
#   sign-macos.sh build/release/Vigil-VERSION-macos-arm64-unsigned.zip
#
# It reads these from the environment. docs/release.md says where each comes from:
#   APPLE_TEAM_ID  APPLE_CERTIFICATE_P12_BASE64  APPLE_CERTIFICATE_PASSWORD
#   APPLE_NOTARY_KEY_P8_BASE64  APPLE_NOTARY_KEY_ID  APPLE_NOTARY_ISSUER_ID
# With none of them the package stays as it is. With only some it stops.
# The name on the certificate is never printed, because logs of this repository are public.
set -euo pipefail
package=${1:?Use scripts/sign-macos.sh PACKAGE}
missing=
found=
for key in APPLE_TEAM_ID APPLE_CERTIFICATE_P12_BASE64 APPLE_CERTIFICATE_PASSWORD APPLE_NOTARY_KEY_P8_BASE64 APPLE_NOTARY_KEY_ID APPLE_NOTARY_ISSUER_ID; do
    if [ -n "${!key:-}" ]; then found="$found $key"; else missing="$missing $key"; fi
done
if [ -z "$found" ]; then
    echo "UNSIGNED: there are no Apple credentials, so $(basename "$package") stays as it is. A Mac warns whoever opens it."
    exit 0
fi
if [ -n "$missing" ]; then echo "Not signed. These are missing:$missing" >&2; exit 1; fi

umask 077
work=$(mktemp -d)
keychain=$work/vigil.keychain-db
before=$(security list-keychains -d user | sed 's/^ *"//; s/"$//')
clean() {
    echo "$before" | tr '\n' '\0' | xargs -0 security list-keychains -d user -s
    security delete-keychain "$keychain" 2> /dev/null || true
    rm -rf "$work"
}
trap clean EXIT
printf '%s' "$APPLE_CERTIFICATE_P12_BASE64" | base64 -D > "$work/certificate.p12"
printf '%s' "$APPLE_NOTARY_KEY_P8_BASE64" | base64 -D > "$work/notary.p8"
password=$(openssl rand -hex 24)
security create-keychain -p "$password" "$keychain"
security set-keychain-settings -lut 3600 "$keychain"
security unlock-keychain -p "$password" "$keychain"
security import "$work/certificate.p12" -k "$keychain" -P "$APPLE_CERTIFICATE_PASSWORD" -T /usr/bin/codesign -T /usr/bin/security > /dev/null
security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k "$password" "$keychain" > /dev/null
# codesign only finds the key if the keychain is on the list.
echo "$before" | tr '\n' '\0' | xargs -0 security list-keychains -d user -s "$keychain"
identity=$(security find-identity -v -p codesigning "$keychain" | grep '"Developer ID Application: ' | grep -F "($APPLE_TEAM_ID)" | awk '{print $2}' | sort -u)
test "$(printf '%s\n' "$identity" | grep -c .)" = 1 || { echo "Expected one valid Developer ID Application certificate of this team in the P12 file" >&2; exit 1; }

ditto -x -k "$package" "$work/open"
app=$work/open/Vigil/Vigil.app
# One program and no libraries, so there is nothing inside to sign first.
codesign --force --options runtime --timestamp --keychain "$keychain" --sign "$identity" "$app" 2> "$work/said" || { grep -v 'Developer ID' "$work/said" >&2; exit 1; }
codesign --verify --deep --strict "$app"
echo "Signed. Waiting for Apple."

notary() { xcrun notarytool "$@" --key "$work/notary.p8" --key-id "$APPLE_NOTARY_KEY_ID" --issuer "$APPLE_NOTARY_ISSUER_ID"; }
ditto -c -k --keepParent "$app" "$work/send.zip"
notary submit "$work/send.zip" --wait --timeout 45m --output-format json > "$work/answer.json" || { cat "$work/answer.json" >&2; exit 1; }
status=$(plutil -extract status raw "$work/answer.json")
if [ "$status" != Accepted ]; then
    echo "Apple said: $status" >&2
    notary log "$(plutil -extract id raw "$work/answer.json")" >&2
    exit 1
fi
xcrun stapler staple -q "$app"
xcrun stapler validate -q "$app"
spctl --assess --type execute "$app" 2> /dev/null || { echo "Gatekeeper refuses the signed app" >&2; exit 1; }

signed=${package/-unsigned/}
rm -f "$signed"
ditto -c -k --keepParent "$work/open/Vigil" "$signed"
rm -f "$package" "$package.sha256"
cd "$(dirname "$signed")"
shasum -a 256 "$(basename "$signed")" > "$(basename "$signed").sha256"
echo "Signed, notarized and stapled: $(basename "$signed")"
