<#
.SYNOPSIS
    Build the Jupyter Book in docs/ and publish it to GitHub Pages (gh-pages branch).

.DESCRIPTION
    1. Checks that the working tree is clean and main is pushed (the site should match origin/main).
    2. Builds the book from scratch (docs/_build/html).
    3. Copies static/ into the site (standalone pages, e.g. static/beams.html).
    4. Replaces the gh-pages branch with the result (ghp-import) and pushes it.

    The site is https://panagop.github.io/ihust/. GitHub Pages takes about a minute to update.

.PARAMETER BuildOnly
    Build and assemble the site, but do not push. Open docs/_build/html/index.html to check it.

.PARAMETER Force
    Publish even if the working tree has changes or main is not pushed.

.EXAMPLE
    .\publish.ps1 -BuildOnly
    .\publish.ps1
#>
[CmdletBinding()]
param(
    [switch]$BuildOnly,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Invoke-Checked([string]$what, [scriptblock]$cmd) {
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)." }
}

# 1. The site should match what is on origin/main
if (-not $BuildOnly -and -not $Force) {
    git fetch -q origin
    $dirty = git status --porcelain
    if ($dirty) { throw "Uncommitted changes. Commit them first, or use -Force.`n$($dirty -join "`n")" }
    $ahead = git rev-list --count origin/main..main
    if ([int]$ahead -gt 0) { throw "main has $ahead commit(s) not pushed. Push first, or use -Force." }
}
$commit = git rev-parse --short HEAD

# 2. Build the book from scratch (executed notebooks stay cached in docs/_build/.jupyter_cache)
$html = Join-Path $PSScriptRoot 'docs\_build\html'
if (Test-Path $html) { Remove-Item -Recurse -Force $html }
Write-Host "Building the book (commit $commit)..."
Invoke-Checked 'jupyter-book build' { uv run --locked jupyter-book build docs }

# 3. Standalone pages
Copy-Item -Recurse -Force (Join-Path $PSScriptRoot 'static') (Join-Path $html 'static')

if ($BuildOnly) {
    Write-Host "Built, not published. Check: $html\index.html"
    return
}

# 4. Replace gh-pages and push (-n: add .nojekyll)
Invoke-Checked 'ghp-import' {
    uv run --locked ghp-import -n -p -f -m "Publish book from main $commit" $html
}
Write-Host "Published main $commit to gh-pages: https://panagop.github.io/ihust/ (live in about a minute)."
