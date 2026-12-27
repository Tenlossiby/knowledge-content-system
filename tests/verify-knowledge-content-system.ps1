# Static contract checks only. No Python or third-party modules required.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$utf8 = [System.Text.UTF8Encoding]::new($false, $true)

function Read-Text([string] $name) {
    try {
        $bytes = [IO.File]::ReadAllBytes((Join-Path $root $name))
        $text = $utf8.GetString($bytes).TrimStart([char]0xfeff)
        return $text.Replace("`r`n", "`n").Replace("`r", "`n")
    } catch {
        throw "${name}: $($_.Exception.Message)"
    }
}

function Test-References($rules) {
    $required = @($rules.PSObject.Properties.Name | Where-Object { $_ -clike 'references/*' })
    $manifest = Read-Text 'skill.yaml'
    $registered = [regex]::Matches($manifest, '(?m)^  - file: (.+)$')
    $names = @($registered | ForEach-Object { $_.Groups[1].Value })
    if ($required.Count -ne 10 -or (Compare-Object $required $names -CaseSensitive)) {
        throw 'skill.yaml: expected each of the ten protocols exactly once'
    }

    $entry = Read-Text 'SKILL.md'
    foreach ($link in [regex]::Matches($entry, '\]\((references/[^)\n]+)\)')) {
        $target = $link.Groups[1].Value
        if ($target -cnotin $required) {
            throw "SKILL.md: unknown protocol $target"
        }
    }
    $section = (($entry -csplit '## 选择性读取\n', 2)[-1] -csplit '\n## ', 2)[0]
    $links = [regex]::Matches($section, '\[([^\]\n]+)\]\((references/[^)\n]+)\)')
    $targets = @($links | ForEach-Object { $_.Groups[2].Value })
    if ($targets.Count -ne 10 -or (Compare-Object $required $targets -CaseSensitive)) {
        throw 'SKILL.md: expected one selection link per protocol'
    }
    foreach ($link in $links) {
        $label = $link.Groups[1].Value
        $target = $link.Groups[2].Value
        if ($label -cne [IO.Path]::GetFileName($target)) {
            throw "SKILL.md: label $label does not match $target"
        }
    }
}

try {
    $rules = Read-Text 'tests/contract.json' | ConvertFrom-Json
    if (-not $rules.PSObject.Properties.Name) {
        throw 'tests/contract.json: empty contract'
    }
    foreach ($file in $rules.PSObject.Properties) {
        $text = Read-Text $file.Name
        foreach ($check in $file.Value.PSObject.Properties) {
            $count = [regex]::Matches($text, $check.Value, 'Multiline').Count
            if ($count -ne 1) {
                throw "$($file.Name): $($check.Name) (expected 1 match, got $count)"
            }
        }
    }
    Test-References $rules
    foreach ($file in Get-ChildItem -LiteralPath $root -Recurse -Force -File) {
        if ($file.Extension -in '.md', '.yaml') {
            $name = [IO.Path]::GetRelativePath($root, $file.FullName)
            if ((Read-Text $name) -match 'Professional Method Compiler') {
                throw "${name}: legacy English name"
            }
        }
    }
    Write-Output 'Knowledge Content System rename acceptance checks: PASS'
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
