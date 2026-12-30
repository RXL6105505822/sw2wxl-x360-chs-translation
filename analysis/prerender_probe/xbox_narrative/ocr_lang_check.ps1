Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
$langs = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages
Write-Output "count=$($langs.Count)"
foreach($l in $langs){ Write-Output ("lang: " + $l.LanguageTag + " / " + $l.DisplayName) }
$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if($e){ Write-Output ("default engine lang: " + $e.RecognizerLanguage.LanguageTag) } else { Write-Output "no default engine" }
