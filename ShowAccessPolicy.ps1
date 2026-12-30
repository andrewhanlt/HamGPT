$ErrorActionPreference = 'Stop'
$status = & "$env:ProgramFiles\Tailscale\tailscale.exe" status --json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $status.BackendState -ne 'Running') { throw 'Connect Tailscale on the desktop first.' }
function Get-MachineLabel($node) {
    if ($node.DNSName) { return $node.DNSName.Split('.')[0] }
    return $node.HostName
}
if ((Get-MachineLabel $status.Self) -ne 'example-desktop') { throw 'Run this on example-desktop.' }
$nodes = @($status.Self) + @($status.Peer.PSObject.Properties.Value)
if ($nodes.Count -ne 3) { throw 'Expected three visible machines. Review the Machines page before replacing the policy.' }
$addresses = [ordered]@{}
foreach ($name in 'example-desktop','example-laptop','example-phone') {
    $match = @($nodes | Where-Object { (Get-MachineLabel $_) -eq $name })
    if ($match.Count -ne 1 -or $match[0].UserID -ne $status.Self.UserID) { throw "Check machine name and ownership for $name." }
    $ip = @($match[0].TailscaleIPs | Where-Object { $_ -match '^100\.(6[4-9]|[789]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}$' })
    if ($ip.Count -ne 1 -or $addresses.Values -contains $ip[0]) { throw "Check Tailscale IPv4 for $name." }
    $addresses[$name] = $ip[0]
}
[ordered]@{
    hosts = $addresses
    grants = @([ordered]@{
        src = @('example-laptop','example-phone')
        dst = @('example-desktop')
        ip = @('tcp:443','tcp:8443','tcp:10000')
    })
} | ConvertTo-Json -Depth 6
