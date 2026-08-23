param(
    [string]$ReferenceRoot = 'E:\daima\CoH3\_coh3_reference\ReferenceAttributes\instances',
    [string]$ProjectRoot = 'C:\Users\ASUS\Documents\PVE_MINI_MOD'
)

$ErrorActionPreference = 'Stop'

$races = @('american', 'british_africa', 'german', 'afrika_korps')
$attribRoot = Join-Path $ProjectRoot 'assets\attrib'
$instancesRoot = Join-Path $attribRoot 'instances'
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$numberPattern = '<float name="(?<field>personnel_pop|vehicle_pop|medic_pop)" value="(?<value>[0-9]+(?:\.[0-9]+)?)"'

New-Item -ItemType Directory -Path $instancesRoot -Force | Out-Null

$modIndex = @'
<mod guid="15653dd2d5294e90b97239f54be92932" locdb_path="..\locdb\PVE_MINI_MOD.locdb" override_instances="True">
</mod>
'@
[System.IO.File]::WriteAllText((Join-Path $attribRoot 'PVE_MINI_MOD.xml'), $modIndex, $utf8NoBom)

$changedFiles = 0
$changedValues = 0
$examples = [System.Collections.Generic.List[string]]::new()

foreach ($kind in @('sbps', 'ebps')) {
    foreach ($race in $races) {
        $sourceDir = Join-Path $ReferenceRoot "$kind\races\$race"
        if (-not (Test-Path -LiteralPath $sourceDir)) {
            continue
        }

        Get-ChildItem -LiteralPath $sourceDir -Recurse -File -Filter '*.xml' | ForEach-Object {
            $sourceFile = $_.FullName
            $original = [System.IO.File]::ReadAllText($sourceFile)
            $fileChanged = $false

            $updated = [regex]::Replace($original, $numberPattern, {
                param($match)

                $oldValue = [double]::Parse(
                    $match.Groups['value'].Value,
                    [System.Globalization.CultureInfo]::InvariantCulture
                )

                if ($oldValue -le 0) {
                    return $match.Value
                }

                # Population is stored per infantry model in SBPs and per
                # vehicle entity in EBPs.
                # Infantry rule: ordinary models cost 1; elite models whose
                # original per-model cost is 3 or more cost 2.
                # Vehicle rule: floor 75% of the original value.
                if ($kind -eq 'sbps') {
                    if ($oldValue -ge 3) {
                        $newValue = 2
                    }
                    else {
                        $newValue = 1
                    }
                }
                else {
                    $newValue = [Math]::Max(1, [Math]::Floor($oldValue * 0.75))
                }
                if ($newValue -eq $oldValue) {
                    return $match.Value
                }

                $script:fileChanged = $true
                $script:changedValues++
                if ($script:examples.Count -lt 20) {
                    $relativeExample = [System.IO.Path]::GetRelativePath($ReferenceRoot, $sourceFile)
                    $script:examples.Add("$relativeExample :: $($match.Groups['field'].Value) $oldValue -> $newValue")
                }

                return $match.Value.Replace(
                    $match.Groups['value'].Value,
                    $newValue.ToString([System.Globalization.CultureInfo]::InvariantCulture)
                )
            })

            if ($fileChanged) {
                $relativePath = [System.IO.Path]::GetRelativePath($ReferenceRoot, $sourceFile)
                $destination = Join-Path $instancesRoot $relativePath
                New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
                [System.IO.File]::WriteAllText($destination, $updated, $utf8NoBom)
                $script:changedFiles++
            }
        }
    }
}

Write-Output "Generated population overrides: $changedFiles files, $changedValues values"
$examples | ForEach-Object { Write-Output $_ }
