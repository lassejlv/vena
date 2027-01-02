# Release Vigil

Nothing here publishes anything. The scripts and the workflow make packages, and a person decides what happens to them.

| Package | For |
|---|---|
| `Vigil-VERSION-macos-arm64.zip` | macOS 15 or newer on an Apple chip |
| `Vigil-VERSION-windows-x64.zip` | 64-bit Windows with a Vulkan driver |
| `Vigil-VERSION-linux-x64.tar.gz` | x86-64 Linux with glibc 2.31 or newer, X11 or XWayland, and a Vulkan driver |

Each holds the game, a `README.txt` for the player, the [notices](desktop.md#license-notices) and `assets/release.txt` with version and commit. `SHA256SUMS.txt` has the checksums. A Mac or Windows package that is not signed has `-unsigned` in its name. Linux has no such signature, so the checksum is all there is.

The title shows the version. `Vigil --version` adds the commit, and `--status` also says which saved game and crash it finds, without opening a window.

## Make a release

1. Set the version in [package.blood](../examples/vigil/package.blood) and `VERSION` in [release.blood](../examples/vigil/src/release.blood). A test compares them. The last number goes up for a fix, the middle one for anything new.
2. Merge it to `main`, and wait until CI is green.
3. On GitHub, open **Actions**, **Release packages**, **Run workflow**. Tick **sign** once the [credentials](#signing) are there. The result is the artifact `vigil-release`.
4. Check the upgrade from the last release, with the Linux packages of both. It plays the old version until it has a save, puts the new one in its place, goes back, and removes it.

   ```sh
   ./scripts/upgrade-check.sh Vigil-OLD-linux-x64.tar.gz Vigil-NEW-linux-x64.tar.gz
   ```

5. Start each package on a real computer of its kind, and note it in the [compatibility table](compatibility.md).
6. Add a saved game of this version to `OLD_SAVES` in [release_tests.blood](../examples/vigil/src/release_tests.blood). From then on every build has to open it.
7. Keep the packages and their checksums for good. They are the way back.

By hand, `./scripts/release.sh` builds what the machine can: on a Mac the Mac package, and with Zig and SDL as in [desktop.md](desktop.md#optional-distribution-build-from-macos) those for Windows and Linux too, all from one command. `release.sh windows linux` works on Linux as well. Then `./scripts/release-check.sh PACKAGE`, or `release-check.ps1` on Windows, tries one as a player gets it.

## Take a release back

1. Take its download away and put the one before it in its place.
2. Tell players to delete the folder of the game and unpack the older one. Their saved game is not in there.
3. Never use a version number twice. What follows gets a new one, also if it is the old code.

An older version opens the saves of a newer one as long as `SAVE_VERSION` in [evening.blood](../examples/vigil/src/evening.blood) is the same, which the upgrade check shows. If the number went up, the older game leaves the newer save alone, continues from the last one of its own, and says so. That one is kept as `slot-one.v1.save`. See [saving](saving.md#a-new-version-of-the-game).

## Ship a fix that keeps saves

- Don't touch `Progress` or `SAVE_VERSION` in a fix. Then players can go forward and back.
- Keep the ids of levels, checkpoints, items and fires. A save names them. A checkpoint that is gone starts its chapter over.
- If `Progress` has to change, raise `SAVE_VERSION`, teach `older_save` the step from the version before, and treat it as a new middle number.
- The saves in `OLD_SAVES` are never edited. If one of them fails, the code is wrong.

Then make a release as above, from `main`.

## Install, upgrade, remove

There is no installer. The game is one folder, or one app on a Mac, and can be put anywhere. It writes nothing beside itself.

| System | The player's folder |
|---|---|
| macOS | `~/Library/Application Support/Vena/vigil` |
| Windows | `%LOCALAPPDATA%\Vena\vigil` |
| Linux | `$XDG_DATA_HOME/Vena/vigil`, else `~/.local/share/Vena/vigil` |

It holds `saves`, `settings.txt`, `controls.txt`, and `reports` if the player asked for one. Deleting the game leaves only this folder, and deleting it removes the rest. Versions before 0.9.0 also kept a copy of the levels in there. The first start of a newer version removes it, except for files that somebody edited.

The graphics driver may keep prepared shaders in a cache of its own, such as `~/.cache/mesa_shader_cache`. It belongs to the driver and is shared by all games.

## Crash reports

While the game runs, its messages go into `running.log` in the player's folder. A game that ends as it should removes the file. If it is still there at the next start, the title offers a report.

- **No report** deletes what was kept.
- **Write a report** makes `reports/crash-1.txt`: version, commit, system, graphics card and driver, the time, and the last 60 messages. The player can copy or delete it there.

Names of the user and the computer are taken out, and of every path only the name of a game file stays. There is no server and no code that sends anything. Forcing the game to quit or losing power looks like a crash too.

If a player sends you one, build its commit. A line such as `blood trap: bounds_check in vena:vena.ready_casters at src/frame/casters.blood:88` names the place. After `blood crash` there are only addresses, and the messages before it have to do. `vena.RunLog`, `crash_left` and `write_crash_report` in [crash.blood](../vena/src/crash.blood) do the same for your own game.

## Signing

Without credentials the same workflow makes unsigned packages and says `UNSIGNED`. With only some of them it stops and names what is missing. Only the two signing jobs of [release.yml](../.github/workflows/release.yml) can read them, a person has to start that workflow, and no push or pull request can. Logs never show the name on a certificate, but everybody who has the signed game can read it there.

### What to get

**Apple**, for Gatekeeper on the Mac:

1. A membership in the [Apple Developer Program](https://developer.apple.com/programs/), 99 USD a year, as a person or a company. That name is on the certificate.
2. A certificate of the kind **Developer ID Application**. Create it in Xcode under Settings, Accounts, Manage Certificates, then export it in Keychain Access with its private key as a `.p12` file with a password.
3. A **Team key** for the App Store Connect API: [App Store Connect](https://appstoreconnect.apple.com/access/integrations/api), Users and Access, Integrations, with the role Developer. The `.p8` file can be downloaded once. Note the key ID and the issuer ID.

**Microsoft**, for Windows:

1. An Azure account with a subscription, and in it an **Artifact Signing** account, Basic, about 10 USD a month from the day it is made. In Denmark this needs a registered business with a CVR number, because private persons are only accepted from the USA and Canada.
2. In that account, a passed identity validation of the kind Public, and a certificate profile of the kind **Public Trust**.
3. An app registration in Microsoft Entra ID with a client secret, and for it the role **Artifact Signing Certificate Profile Signer** on the signing account.

A signature shows who made the game. Windows can still warn about the first downloads of a new one, also with the most expensive certificate, until enough people have started it.

### Where it goes

On GitHub: **Settings**, **Environments**, **New environment**, name it `release`. Under **Deployment branches and tags** allow only `main`. Then add these as **environment secrets**, not as repository secrets:

| Secret | What |
|---|---|
| `APPLE_TEAM_ID` | The ten characters under Membership in the developer account |
| `APPLE_CERTIFICATE_P12_BASE64` | `base64 -i certificate.p12` |
| `APPLE_CERTIFICATE_PASSWORD` | The password of that file |
| `APPLE_NOTARY_KEY_P8_BASE64` | `base64 -i AuthKey_ID.p8` |
| `APPLE_NOTARY_KEY_ID` | The key ID |
| `APPLE_NOTARY_ISSUER_ID` | The issuer ID |
| `WINDOWS_CERTIFICATE_NAME` | The name on the Windows certificate, letter by letter. It is only there so that GitHub blanks it out of the log |
| `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | From the app registration. The secret ends after at most two years |
| `AZURE_SIGNING_ENDPOINT` | The address of the region, such as `https://weu.codesigning.azure.net/` |
| `AZURE_SIGNING_ACCOUNT`, `AZURE_SIGNING_PROFILE` | The names of the signing account and the certificate profile |

Keep the `.p12` and `.p8` files and their password somewhere safe outside the repository. Apple and Windows work without each other, so one of them can come first. On a Mac, `./scripts/sign-macos.sh PACKAGE` does the same by hand with these names in the environment.

## The licence

This repository has no licence, and only its owner can choose one. It belongs in `vena/LICENSE`, because a game that fetches Vena gets only that folder, and the same text in `LICENSE` at the root, where GitHub looks for it. `make check` fails if the two differ. Every pack script, of Vigil and of a [game of your own](start.md#the-licence), then puts it into the package as `VENA-LICENSE.txt`, and until then says that it is missing.

What waits for it: without a licence nobody but the owner may copy, change or pass on the engine, the template or the game, even though everybody can read them. So before a public download, players need at least a sentence that they may play and share it, and a game built on Vena by somebody else needs a licence for the engine. The parts by others keep their own, see [the notices](desktop.md#license-notices).

## What the checks prove

Every push builds the packages and tries them, see [what CI checks](../.github/workflows/README.md).

| Check | Shows | Doesn't show |
|---|---|---|
| Linux, in a clean Debian 12 container without network, read-only, as an ordinary user | It needs glibc 2.31 and the SDL beside it, plays all three chapters without a window, and leaves nothing behind | The window. `upgrade-check.sh` and `window-check.sh` open one with the libraries of a desktop, drawn in software |
| macOS, on GitHub's machine | It links only to what macOS brings, runs without network and without the folders of Xcode, Homebrew and Blood, opens a window, and reports a crash | That a downloaded, unsigned app gets past Gatekeeper without a question, and that it runs on a Mac without any of those tools ever installed |
| Old, new, old and new again on one saved game, on all three systems, 2027-01-02. The old one was `main` at ee25e4d | On Linux both versions continued from it in play. On macOS and Windows both opened to the title, left the save as it was, and the new one found it | Playing on from it on a Mac or on Windows |
| Signing with a certificate made up for the test, on GitHub's Mac, 2027-01-02 | It imports, signs, hides the name and cleans up, as far as Apple's service | Notarization, and all of Azure's part. Both need real credentials |
| Windows, on GitHub's machine | Every library it loads belongs to Windows, the package or the software graphics driver, and the next start finds a crash | A Windows 10 or 11 as people have it. The machine is a Windows Server with Visual Studio on it, outside the PATH of the game |
