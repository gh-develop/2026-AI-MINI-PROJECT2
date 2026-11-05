param(
    [ValidateSet('golden-validate','golden-list','run','report','schema')]
    [string]$Command='golden-validate',
    [string]$Task='',
    [string]$Suite=''
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location $root
$python=Join-Path $root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $python)){ throw '먼저 README에 따라 .venv를 준비하세요.' }
$arguments=@('-m','evaluation.cli',$Command)
if($Task){ $arguments += @('--task',$Task) }
if($Suite){ $arguments += @('--suite',$Suite) }
if($Command -in @('run','report')){ $arguments += @('--output',"evaluation/results/$Command.json") }
& $python @arguments
exit $LASTEXITCODE
