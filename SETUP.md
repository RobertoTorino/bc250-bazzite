<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Setting up a new machine

This gets a new board to the state of the development machine: the same tools, sign-ins, settings and
repositories, with the uncommitted work. `machine-setup.sh`, beside this file, does most of it.

The order is: Bazzite on the new board, a backup on the old machine, the setup on the new one, then the few steps
that belong to the board itself. Without an old machine, part 3b replaces parts 2 and 3.

## What you need

- The new board, with the latest stock BIOS
- A drive for the system, and a USB stick to install from
- A USB stick or drive of your own to carry the backup. The backup holds secrets.
- The old machine, still working, if you have one

## 1. Install Bazzite on the new board

1. Download the image the old machine runs. `rpm-ostree status` there names it on its first line.
2. Write it to the USB stick and start the board from it.
3. Install to the system drive, and make your user account.
4. Start the installed system and connect it to the network.
5. Run `ujust update`, then restart.

The development machine runs `ghcr.io/ublue-os/bazzite:stable`, the desktop version with KDE.
For ps5-bazzite the board runs your own image and kernel instead. Its repository's `SETUP.md` has those steps.

## 2. Make the backup on the old machine

```bash
cd ~/Projects
./machine-setup.sh backup /run/media/$USER/<your drive>
```

It writes `machine-backup-<date>.tar.gz`, about 1 GB. It packs:

- the `Projects` folder, with every repository's history and uncommitted work
- Claude Code's settings, sign-in, plugins, skills and memory
- the git identity, the SSH keys, the GitHub CLI's sign-in and VS Code's settings
- the settings of the suites' apps and of the development tools
- lists of everything installed: Homebrew, Flatpaks, VS Code's extensions, layered packages, kernel arguments

Add `--with-sessions` to take Claude Code's chat sessions along. They add about 300 MB.

`./machine-setup.sh list <archive>` shows what an archive holds.

## 3. Run the setup on the new board

Copy the archive to the new board's home folder. The script is inside the archive, so take it out first:

```bash
cd ~
tar -xzf machine-backup-*.tar.gz --strip-components=1 projects/machine-setup.sh
./machine-setup.sh setup machine-backup-*.tar.gz
```

The setup asks before each step, and you can skip any of them:

1. The home files: sign-ins, SSH keys, git identity, settings
2. The `Projects` folder, in `~/Projects`
3. Homebrew's packages, with VS Code among them
4. The Flatpaks
5. VS Code's extensions, with Claude Code among them
6. The `nexus-tools` distrobox, for `sesearch` and `seinfo`
7. The Rust toolchain
8. The development venv of each repository
9. The packages layered on the image

Good to know:

- A file that is already there is kept. `--force` replaces it.
- `--yes` answers yes to every step. `--dry-run` only says what each step would do.
- Step 5 needs VS Code from step 3. Run the setup a second time if it was skipped.
- Step 9 asks for your password and needs a restart. Leave out packages that belong to the old board.
- Running the setup again is safe. What is installed already is skipped by its own tool.

## 3b. A new machine without an old one

When there is no old machine to back up, `machine-setup.sh fresh` sets the new one up from the internet. Download
the script from a backup or a copy of your own, then run it:

```bash
cd ~
./machine-setup.sh fresh
```

It asks before each step, and skips what is already there:

1. The development tools and VS Code, with Homebrew. The tools are shellcheck, fakeroot, Vale, Node.js, the GitHub
   CLI, actionlint, GNU patch, mawk, uv and nasm.
2. Claude Code in VS Code
3. The GitHub sign-in, in a browser
4. Git's identity and commit signing, with a new SSH key that it adds to GitHub
5. The seven repositories, cloned into `~/Projects`, with the pre-push hook of Nexus
6. The `nexus-tools` distrobox, for `sesearch` and `seinfo`
7. The Rust toolchain
8. The development venv of each repository

The tools are the ones each Bazzite suite's wiki lists under Development, The development machine, with what each
one is for. When that list changes, change `DEV_FORMULAE` in the script with it.

Some things exist only on a machine and in its backups, so a fresh setup cannot bring them back:

- The workspace's own files, such as `CLAUDE.md`, `ACTION-LIST.md` and `ANALYSIS.md`
- Claude Code's memory and settings
- The suites' app settings

Make a backup now and then, so a lost machine costs little: `./machine-setup.sh backup <drive>`.

## 4. What belongs to the board

The script leaves these to you, because they differ per board.

**Kernel arguments.** The setup prints the old machine's arguments and sets none. On a BC-250 the suite's apps set
the ones it needs:

| Argument | What sets it |
|---|---|
| `ttm.pages_limit` | BC-250 Memory Manager, under **GTT limit on the kernel command line** |
| `mitigations=off` | BC-250 Quickfix, **CPU Mitigations Off** |
| `amd_iommu=off` | BC-250 Quickfix, **IOMMU Off** |

**The VRAM split.** BC-250 Memory Manager writes it to the board's CMOS. A new board starts with the firmware's
512 MB.

**The suite's apps.** Install them through the portal, from the checkout:

```bash
cd ~/Projects/bc250-bazzite
./install.sh
```

**The development apps' notifications.** Nexus Dependencies for BC-250 and Nexus Garbage Remover send an hourly
notification once they are installed. Install them from one checkout:

```bash
~/Projects/bc250-bazzite/dev/deps/install.sh
~/Projects/bc250-bazzite/dev/garbage/install.sh
```

**Quickfixes.** Turn on in BC-250 Quickfix what this board needs, for example **Sensors Module** and
**VRM Sensors**.

## 5. Check that it works

```bash
gh auth status                                   # signed in to GitHub
git config --global --list                       # the identity and the signing key
ssh -T git@github.com                            # the SSH key is accepted
cd ~/Projects/bc250-bazzite/core && ../.venv-linux/bin/python -m pytest tests/test_card.py -q   # the venv runs a test
code ~/Projects                                  # VS Code opens, with Claude Code signed in
```

Where a sign-in did not come along, sign in again: `gh auth login`, and Claude Code from its panel in VS Code.

## 6. For a board that is used for tests

A test board can freeze. These make it reachable and readable from another machine:

1. Turn on the SSH server: `sudo systemctl enable --now sshd`.
2. Note the board's address: `ip -brief address`.
3. From the other machine, check the sign-in: `ssh <user>@<address>`.

Keep the development work on the other machine, so a freeze costs no open session.

## 7. Delete the backup

When everything works, delete the archive from the new board and from the drive:

```bash
rm ~/machine-backup-*.tar.gz
```

It holds the SSH private key and the sign-ins of Claude Code and GitHub.
