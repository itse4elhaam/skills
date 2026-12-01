#!/bin/sh
set -eu

# Resolve the primary repository root (not an ephemeral git worktree).
git_common_dir=$(git rev-parse --git-common-dir)
case "$git_common_dir" in
    /*) ;;
    *) git_common_dir=$(cd "$git_common_dir" && pwd) ;;
esac

case "$git_common_dir" in
    */.git) repo_root=${git_common_dir%/.git} ;;
    *) repo_root=$(git rev-parse --show-toplevel) ;;
esac

skills_dir="$HOME/.agents/skills"
mkdir -p "$skills_dir"

link_target_if_safe() {
    link_path=$1
    expected_target=$2
    label=$3

    if [ -L "$link_path" ]; then
        current_target=$(readlink "$link_path" || true)
        if [ "$current_target" != "$expected_target" ]; then
            ln -sfn "$expected_target" "$link_path"
            printf 'Updated %s: %s -> %s\n' "$label" "$link_path" "$expected_target"
        fi
    elif [ ! -e "$link_path" ]; then
        mkdir -p "$(dirname "$link_path")"
        ln -s "$expected_target" "$link_path"
        printf 'Linked %s: %s -> %s\n' "$label" "$link_path" "$expected_target"
    else
        printf 'Warning: %s exists as a non-symlink; leaving untouched\n' "$link_path" >&2
    fi
}

# 1. Link every top-level skill in this repo into ~/.agents/skills/.
#    Repair symlinks pointing at ephemeral worktrees of this repo while
#    preserving unrelated entries (including third-party skills).
for skill_file in "$repo_root"/*/SKILL.md; do
    [ -f "$skill_file" ] || continue
    skill_dir=${skill_file%/SKILL.md}
    skill_name=${skill_dir##*/}
    destination="$skills_dir/$skill_name"

    if [ -L "$destination" ]; then
        current_target=$(readlink "$destination" || true)
        case "$current_target" in
            */worktrees/skills/*/"$skill_name"|*/.worktrees/skills*/"$skill_name")
                ln -sfn "$skill_dir" "$destination"
                printf 'Repaired worktree symlink: %s -> %s\n' "$skill_name" "$skill_dir"
                ;;
        esac
    elif [ ! -e "$destination" ]; then
        ln -s "$skill_dir" "$destination"
        printf 'Linked skill: %s\n' "$skill_name"
    fi
done

# 2. Link Antigravity global skills (CLI, App, IDE) to ~/.agents/skills/.
#    Antigravity reads ~/.gemini/config/skills/ for global skills.
if [ -d "$HOME/.gemini" ]; then
    link_target_if_safe "$HOME/.gemini/config/skills" "$skills_dir" "Antigravity global skills"
fi

# 3. Link T3 Code Antigravity provider configs to ~/.agents/skills/.
#    T3 Code overrides GEMINI_HOME per provider instance, so each provider's
#    config/skills must also point to ~/.agents/skills/.
for provider_dir in "$HOME/.t3/userdata/providers/antigravity"/*; do
    [ -d "$provider_dir" ] || continue
    link_target_if_safe "$provider_dir/config/skills" "$skills_dir" "T3 Antigravity skills"
done
