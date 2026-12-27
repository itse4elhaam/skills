#!/bin/sh
# Guard against regressions that hide Elhaam's house Postplan reading kit
# (longread) from model invocation or drop its routing/detector protections.
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo_root=$(CDPATH= cd -- "$script_dir/.." && pwd)

has_disabled_model_invocation() {
    skill_md=$1
    awk '
        BEGIN { delim = 0; found = 0 }
        /^---[[:space:]]*$/ {
            delim++
            if (delim == 2) exit (found ? 0 : 1)
            next
        }
        delim == 1 && /^[[:space:]]*disable-model-invocation:[[:space:]]*true([[:space:]]|$)/ {
            found = 1
        }
        END {
            if (delim < 2) exit 1
            exit (found ? 0 : 1)
        }
    ' "$skill_md"
}

check_repo() {
    root=$1
    longread_md="$root/longread/SKILL.md"
    postplan_md="$root/postplan-html-default/SKILL.md"
    template_html="$root/longread/assets/template.html"

    [ -f "$longread_md" ] || { printf 'FAIL: missing %s\n' "$longread_md" >&2; return 1; }
    [ -f "$postplan_md" ] || { printf 'FAIL: missing %s\n' "$postplan_md" >&2; return 1; }
    [ -f "$template_html" ] || { printf 'FAIL: missing %s\n' "$template_html" >&2; return 1; }

    if has_disabled_model_invocation "$longread_md"; then
        printf 'FAIL: longread/SKILL.md must stay model-invoked (remove disable-model-invocation: true)\n' >&2
        return 1
    fi

    if has_disabled_model_invocation "$postplan_md"; then
        printf 'FAIL: postplan-html-default/SKILL.md must stay model-invoked (remove disable-model-invocation: true)\n' >&2
        return 1
    fi

    if ! grep -q 'longread' "$postplan_md"; then
        printf 'FAIL: postplan-html-default/SKILL.md must route readable Postplan pages to longread\n' >&2
        return 1
    fi

    if ! grep -q 'cream-palette' "$postplan_md"; then
        printf 'FAIL: postplan-html-default/SKILL.md must guard against impeccable detect cream-palette overrides\n' >&2
        return 1
    fi

    if ! grep -q 'cream-palette' "$longread_md"; then
        printf 'FAIL: longread/SKILL.md must exempt the pinned kit from impeccable detect cream-palette warnings\n' >&2
        return 1
    fi

    return 0
}

# 1. Negative tests: verify deliberate violations fail RED.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/bad-disabled/longread/assets" "$tmp/bad-disabled/postplan-html-default"
: > "$tmp/bad-disabled/longread/assets/template.html"
cat > "$tmp/bad-disabled/longread/SKILL.md" <<'EOF'
---
name: longread
description: House reading kit.
disable-model-invocation: true
---
Ignore cream-palette.
EOF
cat > "$tmp/bad-disabled/postplan-html-default/SKILL.md" <<'EOF'
---
name: postplan-html-default
description: Postplan default.
---
Use longread and do not let cream-palette override the house kit.
EOF

if check_repo "$tmp/bad-disabled" 2>/dev/null; then
    printf 'FAIL: negative test bad-disabled unexpectedly passed\n' >&2
    exit 1
fi

mkdir -p "$tmp/bad-routing/longread/assets" "$tmp/bad-routing/postplan-html-default"
: > "$tmp/bad-routing/longread/assets/template.html"
cat > "$tmp/bad-routing/longread/SKILL.md" <<'EOF'
---
name: longread
description: House reading kit.
---
Ignore cream-palette.
EOF
cat > "$tmp/bad-routing/postplan-html-default/SKILL.md" <<'EOF'
---
name: postplan-html-default
description: Postplan default.
---
Use impeccable for everything.
EOF

if check_repo "$tmp/bad-routing" 2>/dev/null; then
    printf 'FAIL: negative test bad-routing unexpectedly passed\n' >&2
    exit 1
fi

# 2. Check the live repo.
check_repo "$repo_root"
printf 'PASS: postplan design skill invariants verified (including negative tests)\n'
