# Page count + PDF export via Word COM, without bash mangling the $vars.
#
# WHY a file: `powershell.exe -NoProfile -Command "$w = New-Object ..."` run from
# git-bash gets its `$` sigils eaten by the shell and fails with
# "You must provide a value expression following the '+' operator".
# Write this to disk and invoke with -File.
#
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File page_count.ps1 \
#     -Docx "<LETTERS_DIR>/Name - Company Role.docx" \
#     -Pdf  "<SCRATCH>/out.pdf"
#
# Numbers printed: pages (Word's own print count), words.
# If Pfx is closed in another process (a pymupdf doc left open), the export
# step throws "This file is in use by another application or user" — close the
# reader before calling this, or omit -Pdf and export on a later call.

param(
    [Parameter(Mandatory = $true)][string]$Docx,
    [string]$Pdf = ""
)

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open($Docx)
try {
    Write-Output ('pages=' + $doc.ComputeStatistics(2))
    Write-Output ('words=' + $doc.ComputeStatistics(0))
    if ($Pdf -ne "") {
        $doc.ExportAsFixedFormat($Pdf, 17)
        Write-Output ('pdf=' + $Pdf)
    }
}
finally {
    $doc.Close(0)
    $word.Quit()
}
