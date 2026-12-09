param([Parameter(Mandatory=$true)][string]$DocumentPath)
$ErrorActionPreference = "Stop"
$inputFile = (Resolve-Path -LiteralPath $DocumentPath).Path
$outputFile = [IO.Path]::ChangeExtension($inputFile, ".pdf")
$stagedPdf = Join-Path ([IO.Path]::GetDirectoryName($outputFile)) ([guid]::NewGuid().ToString() + ".pdf")
$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $document = $word.Documents.Open($inputFile, $false, $true)
    try {
        $document.Repaginate()
        $document.ExportAsFixedFormat($stagedPdf, 17)
        [IO.File]::Copy($stagedPdf, $outputFile, $true)
        Write-Output "Exported $outputFile"
    } finally {
        $document.Close(0)
    }
} finally {
    $word.Quit()
    if ([IO.File]::Exists($stagedPdf)) { [IO.File]::Delete($stagedPdf) }
}

