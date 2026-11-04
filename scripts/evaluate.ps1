param(
    [ValidateSet('golden-validate','golden-list','run','compare','report','schema')]
    [string]$Command='golden-validate',
    [string]$Task='',
    [string]$Suite='',
    [ValidateSet('A','B','C')][string]$Mode='C'
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location $root
$python=Join-Path $root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $python)){ throw '먼저 README에 따라 .venv를 준비하세요.' }
$arguments=@('-m','evaluation.cli',$Command,'--mode',$Mode)
if($Task){ $arguments += @('--task',$Task) }
if($Suite){ $arguments += @('--suite',$Suite) }
if($Command -in @('run','compare','report')){ $arguments += @('--output',"evaluation/results/$Command.json") }
& $python @arguments
exit $LASTEXITCODE
