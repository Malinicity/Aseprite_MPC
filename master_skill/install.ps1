# Windows installer wrapper for the tested Python transactional installer.
# Installs only Agent Skills; never modifies client MCP configurations.
[CmdletBinding()]
param(
    [ValidateSet('Codex', 'ClaudeDesktop', 'ClaudeCode', 'Antigravity', 'OpenCode', 'Hermes', 'All')]
    [string[]]$Client = @('Codex'),
    [ValidateSet('User', 'Project')]
    [string]$Scope = 'User',
    [string]$ProjectRoot = '',
    [switch]$Replace,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$cmd = Get-Command python -ErrorAction Stop
$pyArgs = @((Join-Path $PSScriptRoot 'scripts\install_skill.py'), '--clients') + $Client + @('--scope', $Scope.ToLowerInvariant())
if ($Scope -eq 'Project') {
    if (-not $ProjectRoot) { throw '-ProjectRoot is required with -Scope Project' }
    $pyArgs += @('--project-root', $ProjectRoot)
}
if ($Replace) { $pyArgs += '--replace' }
if ($DryRun) { $pyArgs += '--dry-run' }
& $cmd.Source @pyArgs
if ($LASTEXITCODE -ne 0) { throw "Skill install failed with Python exit code $LASTEXITCODE" }
