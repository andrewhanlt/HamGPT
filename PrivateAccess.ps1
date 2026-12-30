param([switch]$ApprovedDevicesOnly,[switch]$IncludeNotifications)
. "$PSScriptRoot\..\scripts\common.ps1"
if(!$ApprovedDevicesOnly){throw 'Sign into Tailscale and restrict the tailnet policy to approved devices before using -ApprovedDevicesOnly.'}
$status=tailscale status --json | ConvertFrom-Json
if($status.BackendState -ne 'Running'){throw 'Complete Tailscale sign-in first'}
$dns=$status.Self.DNSName.TrimEnd('.')
if(!$dns){throw 'Enable MagicDNS and HTTPS first'}
$old=tailscale serve status --json | ConvertFrom-Json
Require-Success
if($old.TCP -or $old.Web){throw 'Existing Serve configuration. Review manually to avoid replacing it.'}
$map=@{443=3000;8443=8787}
if($IncludeNotifications){$map[10000]=8888}
foreach($p in $map.Keys){
 tailscale serve --bg "--https=$p" "http://127.0.0.1:$($map[$p])"
 Require-Success
 "https://$($dns):$p" | Tee-Object -FilePath private/addresses.txt -Append
}
tailscale serve status
