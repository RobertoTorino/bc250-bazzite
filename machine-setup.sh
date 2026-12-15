#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Moves the development setup of this machine to a new one. Run "backup" here, carry the archive over on a drive of
# your own, and run "setup" there. SETUP.md beside this script has the steps around it.
#
#   ./machine-setup.sh backup [folder] [--with-sessions]   # writes machine-backup-<date>.tar.gz (default: ~)
#   ./machine-setup.sh list <archive>                      # what the archive holds
#   ./machine-setup.sh setup <archive> [--yes] [--dry-run] [--force]
#   ./machine-setup.sh fresh [--yes] [--dry-run]                # a new machine without a backup
#
# backup packs:
#   - the Projects folder, with every repository's .git and uncommitted work, without venvs and build output
#   - Claude Code's settings, sign-in, plugins, skills and memory (--with-sessions: the chat sessions too)
#   - the git identity, the SSH keys and hosts, the GitHub CLI's sign-in, VS Code's settings
#   - the settings of the suites' apps and of the development tools in ~/.config
#   - lists of what is installed: Homebrew, Flatpaks, VS Code's extensions, layered packages, kernel arguments,
#     distroboxes, the Rust toolchain, user units
#   - this script and SETUP.md
#
# setup puts the files back and installs from the lists, one step at a time. It asks before each step (--yes: no
# questions; --dry-run: only say what it would do). A file that is already there is kept (--force replaces it).
# Layered packages are installed only after a yes, because they need a restart. Kernel arguments are printed,
# never set: they belong to the board they came from.
#
# fresh sets up a machine from nothing, when there is no old machine to back up: the development tools (the list
# in each Bazzite suite's wiki, Development, The development machine), VS Code with Claude Code, the GitHub sign-in,
# git's identity and signing, the repositories cloned into ~/Projects with Nexus's pre-push hook, the nexus-tools
# distrobox, Rust and the venvs. It asks before each step, as setup does.
#
# The archive holds secrets (the SSH private key, the sign-ins of Claude Code and GitHub). Keep it on a drive of
# your own, never in a repository, and delete it from the new machine once that works. Bazzite only.
set -uo pipefail

SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
PROJECTS=${PROJECTS:-$SELF}                      # the folder backup packs; setup restores to ~/Projects
export PATH="$PATH:${HOMEBREW_PREFIX:-/home/linuxbrew/.linuxbrew}/bin:$HOME/.cargo/bin:$HOME/.local/bin"

info() { printf '\033[1;35m==>\033[0m %s\n' "$1"; }
warn() { printf '\033[1;33mWARNING:\033[0m %s\n' "$1" >&2; }
die()  { printf '\033[1;31mERROR:\033[0m %s\n' "$1" >&2; exit 1; }
usage() { sed -n '3,31p' "$0" | sed 's/^# \{0,1\}//'; }

# Files and folders of the home folder, taken when they exist. ~/.ssh is taken by name, not whole.
HOME_PATHS=(
    .claude.json
    .claude/settings.json .claude/settings.local.json .claude/keybindings.json .claude/CLAUDE.md
    .claude/.credentials.json .claude/plugins .claude/skills
    .gitconfig
    .ssh/config .ssh/known_hosts .ssh/allowed_signers .ssh/authorized_keys
    .config/gh .config/vale
    .config/Code/User/settings.json .config/Code/User/keybindings.json .config/Code/User/snippets
)

# The development tools from Homebrew: the prerequisites and the optional tools of The development machine in each
# Bazzite suite's wiki (Development). shellcheck comes with actionlint too, but is named for itself.
DEV_FORMULAE=(shellcheck fakeroot vale node gh actionlint gpatch mawk uv nasm)
DEV_CASKS=(ublue-os/tap/visual-studio-code-linux)
DEV_EXTENSIONS=(anthropic.claude-code)             # Claude Code in VS Code
REPOS=("RobertoTorino/bc250-bazzite bc250-bazzite" "RobertoTorino/ps5-bazzite ps5-bazzite"
       "RobertoTorino/nexus Nexus" "RobertoTorino/windows-portable Nexus/windows-portable"
       "RobertoTorino/bc250-bazzite-suite bc250-bazzite-suite" "RobertoTorino/ps5-bazzite-suite ps5-bazzite-suite"
       "RobertoTorino/bc250-video-unit bc250-video-unit")
TOOLBOX_IMAGE=registry.fedoraproject.org/fedora-toolbox:44

# What is taken by pattern: Claude Code's memory, the SSH keys, the settings of the suites' apps and tools.
home_globs() {
    local sessions=$1 path
    for path in "$HOME"/.claude/projects/*/memory "$HOME"/.ssh/id_* "$HOME"/.config/bc250-* \
                "$HOME"/.config/bazzite-* "$HOME"/.config/ps5-* "$HOME"/.config/nexus-* \
                "$HOME"/.config/windows-portable-suite; do
        [ -e "$path" ] && printf '%s\n' "${path#"$HOME"/}"
    done
    if $sessions; then
        for path in "$HOME"/.claude/projects/*/*.jsonl; do
            [ -e "$path" ] && printf '%s\n' "${path#"$HOME"/}"
        done
    fi
    return 0
}

# One list per source into $1. A source whose tool is missing says so in its file.
write_lists() {
    local lists=$1
    mkdir -p "$lists"
    if command -v brew >/dev/null; then
        brew bundle dump --force --file="$lists/Brewfile" >/dev/null 2>&1 || warn "brew bundle dump failed"
    else
        echo "# brew is not installed" >"$lists/Brewfile"
    fi
    if command -v flatpak >/dev/null; then
        flatpak list --app --columns=application,origin >"$lists/flatpaks.txt" 2>/dev/null
    else
        echo "# flatpak is not installed" >"$lists/flatpaks.txt"
    fi
    if command -v code >/dev/null; then
        code --list-extensions >"$lists/vscode-extensions.txt" 2>/dev/null
    else
        echo "# code (VS Code) is not installed" >"$lists/vscode-extensions.txt"
    fi
    : >"$lists/layered-packages.txt"
    if command -v rpm-ostree >/dev/null; then
        rpm-ostree status >"$lists/rpm-ostree-status.txt" 2>/dev/null
        rpm-ostree kargs >"$lists/kargs.txt" 2>/dev/null
        rpm-ostree status --json 2>/dev/null | python3 -c '
import json, sys
booted = [d for d in json.load(sys.stdin)["deployments"] if d.get("booted")]
print("\n".join((booted[0].get("requested-packages") or []) if booted else []))' >"$lists/layered-packages.txt" 2>/dev/null
    else
        echo "# rpm-ostree is not installed" | tee "$lists/rpm-ostree-status.txt" >"$lists/kargs.txt"
    fi
    if command -v distrobox >/dev/null; then
        distrobox list --no-color 2>/dev/null | awk -F'|' 'NR > 1 { gsub(/ /, "", $2); gsub(/ /, "", $4); print $2, $4 }' \
            >"$lists/distroboxes.txt"
    else
        echo "# distrobox is not installed" >"$lists/distroboxes.txt"
    fi
    if command -v rustup >/dev/null; then
        { rustup toolchain list; rustup component list --installed; } >"$lists/rustup.txt" 2>/dev/null
    else
        echo "# rustup is not installed" >"$lists/rustup.txt"
    fi
    if command -v systemctl >/dev/null; then
        systemctl --user list-timers --all --no-pager >"$lists/user-timers.txt" 2>/dev/null
        ls "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user" >"$lists/user-units.txt" 2>/dev/null
    fi
    { ls "$HOME/.local/bin" 2>/dev/null; } >"$lists/local-bin.txt"
    { ls "$HOME/.ssh" 2>/dev/null; } >"$lists/ssh-files.txt"
    { uname -r; cat /etc/os-release 2>/dev/null | grep -E '^(NAME|VERSION|VARIANT)='; } >"$lists/system.txt"
    date -Is >"$lists/packed-at.txt"
}

TMP=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT

backup() {
    local folder=$HOME sessions=false arg relpath archive
    for arg in "$@"; do
        case "$arg" in
            --with-sessions) sessions=true ;;
            -*) die "unknown option: $arg" ;;
            *) folder=$arg ;;
        esac
    done
    [ -d "$folder" ] || die "no such folder: $folder"
    [ -d "$PROJECTS" ] || die "no such Projects folder: $PROJECTS"
    TMP=$(mktemp -d -p /var/tmp machine-backup.XXXXXX)
    mkdir -p "$TMP/home" "$TMP/projects"
    local paths=()
    for relpath in "${HOME_PATHS[@]}"; do
        [ -e "$HOME/$relpath" ] && paths+=("$relpath")
    done
    while IFS= read -r relpath; do
        [ -n "$relpath" ] && paths+=("$relpath")
    done < <(home_globs "$sessions")
    [ "${#paths[@]}" -gt 0 ] || die "nothing to pack in $HOME"
    info "Packing ${#paths[@]} paths of the home folder"
    tar -C "$HOME" -cf - --exclude='*/__pycache__' --exclude='.ssh/agent' "${paths[@]}" | tar -C "$TMP/home" -xf - \
        || die "copying the home files failed"
    info "Packing $PROJECTS (repositories with their uncommitted work; no venvs, no build output)"
    tar -C "$PROJECTS" -cf - --exclude='.venv-*' --exclude='__pycache__' --exclude='.pytest_cache' \
        --exclude='node_modules' --exclude='./*/site' --exclude='./*/*/site' --exclude='target' \
        --exclude='.ruff_cache' --exclude='.mypy_cache' --exclude='.cache' --exclude='.test-temp' \
        --exclude='machine-backup-*.tar.gz' . \
        | tar -C "$TMP/projects" -xf - || die "copying $PROJECTS failed"
    info "Writing the lists of what is installed"
    write_lists "$TMP/lists"
    archive="$folder/machine-backup-$(date +%Y%m%d-%H%M%S).tar.gz"
    (umask 077 && tar -C "$TMP" -czf "$archive" home projects lists) || die "writing $archive failed"
    chmod 600 "$archive"
    info "Done: $archive ($(du -h "$archive" | cut -f1))"
    info "It holds secrets: keep it on your own drive, never in a repository."
}

list() {
    [ -f "$1" ] || die "no such archive: $1"
    tar -tzf "$1" | awk -F/ '{ print $1 "/" $2 ($3 != "" && $1 != "lists" ? "/" $3 : "") }' | sort -u
}

YES=false
DRY=false

# Asks before a step; yes with --yes. With --dry-run it names the step and answers no.
step() {
    local answer
    printf '\n\033[1;35m==>\033[0m %s\n' "$1"
    $DRY && { echo "    (dry run: skipped)"; return 1; }
    $YES && return 0
    read -r -p "    Do this now? [Y/n] " answer </dev/tty || return 1
    case "$answer" in n|N|no|No) return 1 ;; *) return 0 ;; esac
}

run() {
    echo "    \$ $*"
    "$@" || warn "that command failed; the rest goes on"
}

# The nexus-tools distrobox with setools: sesearch and seinfo in ~/.local/bin.
make_distrobox() {
    run distrobox create --name nexus-tools --image "$1" --yes
    run distrobox enter nexus-tools -- sudo dnf -y install setools-console
    run distrobox enter nexus-tools -- distrobox-export --bin /usr/bin/sesearch --export-path "$HOME/.local/bin"
    run distrobox enter nexus-tools -- distrobox-export --bin /usr/bin/seinfo --export-path "$HOME/.local/bin"
}

install_rust() {
    echo "    \$ curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --component clippy"
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --component clippy \
        || warn "rustup did not install"
}

# The development venv of every repository in $1 that has a requirements-dev.txt.
make_venvs() {
    local req repo
    for req in "$1"/*/requirements-dev.txt "$1"/*/*/requirements-dev.txt; do
        [ -f "$req" ] || continue
        repo=$(dirname "$req")
        [ "$(basename "$repo")" = windows-portable ] && continue      # Windows' venv: made on Windows
        [ -f "$repo/.git" ] || [ -d "$repo/.git" ] || continue          # a repository's root only
        [ -x "$repo/.venv-linux/bin/python" ] && { echo "    $repo/.venv-linux is there"; continue; }
        run python3 -m venv "$repo/.venv-linux"
        run "$repo/.venv-linux/bin/python" -m pip install -q -r "$req"
    done
}

setup() {
    local archive="" force=false arg lists target keep=(--skip-old-files --warning=existing-file)
    for arg in "$@"; do
        case "$arg" in
            --yes) YES=true ;;
            --dry-run) DRY=true ;;
            --force) force=true ;;
            -*) die "unknown option: $arg" ;;
            *) archive=$arg ;;
        esac
    done
    [ -f "$archive" ] || die "setup needs the archive"
    [ "$(id -u)" -ne 0 ] || die "Run this as your own user, not with sudo."
    $force && keep=(--overwrite)
    TMP=$(mktemp -d -p /var/tmp machine-setup.XXXXXX)
    lists=$TMP/lists
    tar -C "$TMP" -xzf "$archive" lists || die "the archive has no lists"
    info "Packed at $(cat "$lists/packed-at.txt" 2>/dev/null) on: $(tr '\n' ' ' <"$lists/system.txt" 2>/dev/null)"

    if step "1. Put the home files back: sign-ins, SSH keys, git identity, settings (a file that is there stays)"; then
        tar -C "$HOME" -xzf "$archive" --strip-components=1 "${keep[@]}" home || warn "extracting the home files failed"
        chmod 700 "$HOME/.ssh" 2>/dev/null || true
        chmod 600 "$HOME"/.ssh/id_* "$HOME/.claude/.credentials.json" 2>/dev/null || true
        chmod 644 "$HOME"/.ssh/*.pub 2>/dev/null || true
    fi

    target=$HOME/Projects
    if step "2. Put the Projects folder back in $target (repositories with their uncommitted work)"; then
        mkdir -p "$target"
        tar -C "$target" -xzf "$archive" --strip-components=1 "${keep[@]}" projects \
            || warn "extracting the Projects folder failed"
    fi

    if command -v brew >/dev/null; then
        step "3. Install Homebrew's packages from the Brewfile (VS Code among them)" \
            && run brew bundle --file="$lists/Brewfile"
    else
        warn "3. Homebrew is missing: it comes with Bazzite. Skipped."
    fi

    if step "4. Install the Flatpaks"; then
        grep -v '^#' "$lists/flatpaks.txt" | while IFS=$'\t' read -r app origin; do
            [ -n "$app" ] && run flatpak install -y --noninteractive "${origin:-flathub}" "$app"
        done
    fi

    if command -v code >/dev/null; then
        if step "5. Install VS Code's extensions (Claude Code among them)"; then
            grep -v '^#' "$lists/vscode-extensions.txt" | while read -r extension; do
                [ -n "$extension" ] && run code --install-extension "$extension"
            done
        fi
    else
        warn "5. VS Code is not installed yet (step 3 installs it). Run setup again for its extensions."
    fi

    if grep -q '^nexus-tools ' "$lists/distroboxes.txt" 2>/dev/null; then
        if step "6. Make the nexus-tools distrobox with setools (sesearch and seinfo in ~/.local/bin)"; then
            make_distrobox "$(awk '$1 == "nexus-tools" { print $2 }' "$lists/distroboxes.txt")"
        fi
    fi

    if ! grep -q '^#' "$lists/rustup.txt" 2>/dev/null && ! command -v rustup >/dev/null; then
        if step "7. Install the Rust toolchain with rustup (for the native core of the Remote Play apps)"; then
            install_rust
        fi
    fi

    if step "8. Make the development venv of every repository that has a requirements-dev.txt"; then
        make_venvs "$target"
    fi

    if [ -s "$lists/layered-packages.txt" ]; then
        packages=$(tr '\n' ' ' <"$lists/layered-packages.txt")
        echo
        info "9. The old machine had these packages layered on the image: $packages"
        echo "    Some belong to that board (a GPU governor, for example). Leave out what this one does not need."
        if step "   Layer them all now with rpm-ostree (asks for your password; active after a restart)"; then
            # shellcheck disable=SC2086  # one argument per package
            run rpm-ostree install --idempotent $packages
        else
            echo "    By hand: rpm-ostree install $packages"
        fi
    fi

    echo
    info "Not done by this script, on purpose:"
    cat <<EOT
    - Kernel arguments. The old machine had: $(cat "$lists/kargs.txt" 2>/dev/null)
      They belong to that board. Set what this one needs with: rpm-ostree kargs --append-if-missing=<argument>
    - The suite's apps. Install them through the portal, from the checkout in $target.
    - Signing in again where a sign-in did not come along: gh auth status, and Claude Code in VS Code.
    - Deleting the archive. Do that once everything works: rm $archive
EOT
}

# A new machine without a backup: everything the development needs, from the internet.
fresh() {
    local arg target=$HOME/Projects entry repo folder name email key
    for arg in "$@"; do
        case "$arg" in
            --yes) YES=true ;;
            --dry-run) DRY=true ;;
            *) die "unknown option: $arg" ;;
        esac
    done
    [ "$(id -u)" -ne 0 ] || die "Run this as your own user, not with sudo."

    if command -v brew >/dev/null; then
        if step "1. Install the development tools with Homebrew: ${DEV_FORMULAE[*]}, and VS Code"; then
            run brew install "${DEV_FORMULAE[@]}"
            run brew install --cask "${DEV_CASKS[@]}"
        fi
    else
        warn "1. Homebrew is missing: it comes with Bazzite. Skipped."
    fi

    if command -v code >/dev/null; then
        if step "2. Install Claude Code in VS Code"; then
            for entry in "${DEV_EXTENSIONS[@]}"; do
                run code --install-extension "$entry"
            done
        fi
    else
        warn "2. VS Code is not installed yet (step 1 installs it). Run fresh again for Claude Code."
    fi

    if command -v gh >/dev/null && ! gh auth status >/dev/null 2>&1; then
        step "3. Sign in to GitHub with the GitHub CLI (opens a browser)" \
            && run gh auth login --git-protocol https --web --scopes admin:ssh_signing_key,admin:public_key
    fi

    key=$HOME/.ssh/id_ed25519
    if [ -z "$(git config --global user.email)" ] || [ ! -f "$key" ]; then
        if step "4. Set git's identity and sign commits with a new SSH key"; then
            if [ -z "$(git config --global user.email)" ]; then
                read -r -p "    Your name for commits: " name </dev/tty
                read -r -p "    Your GitHub noreply email (GitHub, Settings, Emails): " email </dev/tty
                run git config --global user.name "$name"
                run git config --global user.email "$email"
            fi
            if [ ! -f "$key" ]; then
                mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
                run ssh-keygen -t ed25519 -N "" -C "$(git config --global user.email)" -f "$key"
                if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
                    run gh ssh-key add "$key.pub" --type authentication --title "$(hostname -s) (machine-setup.sh)"
                    run gh ssh-key add "$key.pub" --type signing --title "$(hostname -s) signing (machine-setup.sh)"
                else
                    echo "    Add $key.pub to GitHub twice, as an authentication and as a signing key (Settings, SSH and GPG keys)."
                fi
            fi
            run git config --global gpg.format ssh
            run git config --global user.signingkey "$key.pub"
            run git config --global commit.gpgsign true
            echo "$(git config --global user.email) $(cat "$key.pub")" >"$HOME/.ssh/allowed_signers"
            run git config --global gpg.ssh.allowedSignersFile "$HOME/.ssh/allowed_signers"
        fi
    fi

    if step "5. Clone the repositories into $target"; then
        mkdir -p "$target"
        for entry in "${REPOS[@]}"; do
            repo=${entry% *}
            folder=$target/${entry#* }
            if [ -e "$folder/.git" ]; then
                echo "    $folder is there"
                continue
            fi
            run gh repo clone "$repo" "$folder"
        done
        # A checkout with tools/git-setup.sh (Nexus) gets its pre-push hook, once per clone.
        for entry in "${REPOS[@]}"; do
            folder=$target/${entry#* }
            [ -x "$folder/tools/git-setup.sh" ] && run "$folder/tools/git-setup.sh"
        done
    fi

    if command -v distrobox >/dev/null && ! distrobox list --no-color 2>/dev/null | grep -q ' nexus-tools '; then
        step "6. Make the nexus-tools distrobox with setools (sesearch and seinfo in ~/.local/bin)" \
            && make_distrobox "$TOOLBOX_IMAGE"
    fi

    if ! command -v rustup >/dev/null; then
        step "7. Install the Rust toolchain with rustup (for the native core of the Remote Play apps)" && install_rust
    fi

    step "8. Make the development venv of every repository that has a requirements-dev.txt" && make_venvs "$target"

    echo
    info "Not done by this script, on purpose:"
    cat <<EOT
    - What belongs to the board: kernel arguments, the VRAM split and the quickfixes. SETUP.md, part 4, has them.
    - The suite's apps. Install them through the portal, from the checkout in $target.
    - The hourly notifications of Nexus Dependencies and Nexus Garbage Remover: run dev/deps/install.sh and
      dev/garbage/install.sh in one checkout.
    - Signing in to Claude Code, from its panel in VS Code.
    - The workspace's CLAUDE.md, ACTION-LIST.md and ANALYSIS.md, and Claude Code's memory: they live only on a
      machine and in its backups.
EOT
}

case "${1:-}" in
    backup) shift; backup "$@" ;;
    list) [ -n "${2:-}" ] || die "list needs the archive"; list "$2" ;;
    setup) shift; setup "$@" ;;
    fresh) shift; fresh "$@" ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac
