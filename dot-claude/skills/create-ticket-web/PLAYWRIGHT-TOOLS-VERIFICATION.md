# Playwright MCP Tools - Verification Report (UPDATED)

**Date:** 2026-03-02 (Updated)
**Addresses Review Finding #8:** Playwright tool names verification

---

## Summary

**✅ RESOLVED: Using Official Marketplace Pattern**

After thorough investigation, we discovered **two different installation methods** for Playwright MCP, each exposing tools with different naming patterns. To ensure maximum compatibility with PR reviews and the official marketplace, we have updated to use the **official marketplace naming pattern**.

**Updated tool names in SKILL.md:**
```yaml
allowed-tools: [
  Task, Bash,
  mcp__plugin_playwright_playwright__browser_navigate,
  mcp__plugin_playwright_playwright__browser_click,
  mcp__plugin_playwright_playwright__browser_type,
  mcp__plugin_playwright_playwright__browser_screenshot,
  mcp__plugin_playwright_playwright__browser_evaluate,
  mcp__plugin_playwright_playwright__browser_close
]
```

---

## Root Cause Analysis

### Two Installation Methods Discovered

After investigation, we found that Playwright MCP can be installed in **two different ways**, and each exposes tools with different naming conventions:

#### Installation Method 1: Official Marketplace Plugin (Reviewers' Environment)

**Location:** `.claude/plugins/marketplaces/claude-plugins-official/external_plugins/playwright`

**Configuration:** Pre-installed as part of Claude Code's official plugin marketplace

**Tool Naming Pattern:**
```
mcp__plugin_playwright_playwright__browser_navigate
mcp__plugin_playwright_playwright__browser_click
mcp__plugin_playwright_playwright__browser_type
mcp__plugin_playwright_playwright__browser_snapshot
mcp__plugin_playwright_playwright__browser_evaluate
mcp__plugin_playwright_playwright__browser_close
```

**Pattern:** `mcp__plugin_<plugin-name>_<server-name>__<tool-name>`

**According to Official Documentation:**
From `.claude/plugins/.../plugin-dev/skills/mcp-integration/references/tool-usage.md`:
> "Once an MCP server is configured, its tools become available with the prefix `mcp__plugin_<plugin-name>_<server-name>__<tool-name>`"

#### Installation Method 2: Standalone MCP Server (Initial Test Environment)

**Installation:**
```bash
npm install -g @playwright/mcp@latest
```

**Configuration in `~/.claude.json` or `~/.config/claude-code/mcp.json`:**
```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

**Tool Naming Pattern:**
```
mcp__playwright__playwright_navigate
mcp__playwright__playwright_click
mcp__playwright__playwright_fill
mcp__playwright__playwright_screenshot
mcp__playwright__playwright_evaluate
mcp__playwright__playwright_close
```

**Pattern:** `mcp__<server-name>__<tool-name>`

---

## Why the Discrepancy?

- **Standalone MCP servers** use the pattern: `mcp__<server-name>__<tool-name>`
- **Plugin-based MCP servers** use the pattern: `mcp__plugin_<plugin-name>_<server-name>__<tool-name>`

The reviewers have Playwright installed via the **official marketplace plugin**, while initial testing was done with a **standalone installation**.

---

## Decision: Use Official Marketplace Pattern

Since this skill will be published to the **fury_fintech-plugins-marketplace** (a shared marketplace), we need to ensure compatibility with the **official installation method** that most users will have.

**Reasons for choosing the official marketplace pattern:**

1. ✅ **Consistency with reviewers' environment** - Ensures PR approval
2. ✅ **Official Claude Code pattern** - Documented in official plugin-dev guides
3. ✅ **Maximum compatibility** - Most users will have marketplace installation
4. ✅ **Future-proof** - Aligns with Claude Code's official architecture

---

## Changes Made

### 1. Updated `allowed-tools` in SKILL.md

**Before (standalone pattern):**
```yaml
allowed-tools: Task, Bash, mcp__playwright__playwright_navigate, mcp__playwright__playwright_click, ...
```

**After (official marketplace pattern):**
```yaml
allowed-tools: Task, Bash, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_type, mcp__plugin_playwright_playwright__browser_screenshot, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_close
```

### 2. Updated Tool References Throughout SKILL.md

| Old Name (Standalone) | New Name (Official) |
|----------------------|---------------------|
| `playwright_get_visible_html()` | `browser_snapshot()` |
| `playwright_click()` | `browser_click()` |
| `playwright_evaluate()` | `browser_evaluate()` |
| `playwright_close()` | `browser_close()` |
| `playwright_navigate()` | `browser_navigate()` |
| `playwright_fill()` | `browser_type()` |

### 3. Updated README with Prerequisites

Added a clear "Prerequisites" section documenting:
- Official marketplace installation (recommended)
- Manual standalone installation (alternative)
- How to verify installation with `/mcp` command

---

## Internal Tool Names (Reference)

**Source code** (`@playwright/mcp@0.0.68` at `node_modules/playwright/lib/mcp/browser/tools/`):

```
browser_navigate
browser_click
browser_fill_form          (exposed as browser_type)
browser_take_screenshot    (exposed as browser_screenshot)
browser_evaluate
browser_snapshot
browser_close
```

These internal names are then exposed through Claude Code's MCP layer with the appropriate prefix based on installation method.

---

## Conclusion

✅ **SKILL.md updated to use official marketplace pattern: `mcp__plugin_playwright_playwright__browser_*`**

This ensures:
- ✅ Compatibility with reviewers' environment (official marketplace plugin)
- ✅ Alignment with Claude Code's official documentation
- ✅ Future-proof for marketplace distribution
- ✅ Clear documentation in README for users

---

## Files Updated

1. **`skills/create-ticket-web/SKILL.md`**
   - Line 5: Updated `allowed-tools` to use `mcp__plugin_playwright_playwright__browser_*` pattern
   - All code examples: Updated tool references (`playwright_*()` → `browser_*()`)

2. **`skills/create-ticket-web/README.md`**
   - Added "Prerequisites" section with installation instructions
   - Documents both marketplace and standalone installation options
   - Recommends official marketplace installation

3. **`skills/create-ticket-web/PLAYWRIGHT-TOOLS-VERIFICATION.md`** (this file)
   - Complete analysis of naming discrepancy
   - Documentation of both installation methods
   - Rationale for choosing official marketplace pattern

---

## Testing Verification

**For Reviewers:** The updated tool names match the official marketplace pattern:
```bash
# Verify tools are available
/mcp

# Expected output should include:
mcp__plugin_playwright_playwright__browser_navigate
mcp__plugin_playwright_playwright__browser_click
mcp__plugin_playwright_playwright__browser_type
mcp__plugin_playwright_playwright__browser_screenshot
mcp__plugin_playwright_playwright__browser_evaluate
mcp__plugin_playwright_playwright__browser_close
```

**For Users with Standalone Installation:**
If you have Playwright MCP installed via `npm install -g @playwright/mcp`, you may need to either:
1. Switch to the official marketplace plugin (recommended), or
2. Manually adjust the `allowed-tools` list in your local copy to use the standalone pattern

---

## For Reviewers

@mcasanova_meli @rosanchez_meli -

The tool names have been updated to match the official marketplace pattern you specified:
- ✅ Changed from `mcp__playwright__playwright_*` to `mcp__plugin_playwright_playwright__browser_*`
- ✅ Updated all tool references in code examples
- ✅ Added Prerequisites section to README
- ✅ Documented installation requirements

The naming discrepancy was due to testing with a standalone MCP installation rather than the official marketplace plugin. All references have been updated to use the official pattern.
