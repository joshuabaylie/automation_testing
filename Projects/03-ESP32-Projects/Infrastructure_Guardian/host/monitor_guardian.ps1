<#
.SYNOPSIS
    Monitor Infrastructure Guardian through its HTTP JSON API.
.EXAMPLE
    .\monitor_guardian.ps1 -GuardianIP 192.168.1.69 -Once
.EXAMPLE
    .\monitor_guardian.ps1 -GuardianIP 192.168.1.69 -IntervalSeconds 5 -CsvPath guardian_host.csv
#>
[CmdletBinding()]
param(
    [string]$GuardianIP = '192.168.1.69',
    [ValidateRange(1,3600)][int]$IntervalSeconds = 5,
    [ValidateRange(1,120)][int]$TimeoutSeconds = 15,
    [switch]$Once,
    [string]$CsvPath
)

$uri = "http://${GuardianIP}/api/status"
Write-Host "Infrastructure Guardian | $uri" -ForegroundColor Cyan
Write-Host 'Press Ctrl+C to stop continuous monitoring.'

do {
    try {
        # Retrieve and deserialize the JSON response.
        $status = Invoke-RestMethod -Uri $uri -Method Get `
            -TimeoutSec $TimeoutSeconds -ErrorAction Stop
        foreach ($section in @('sensors','security','network','logging','http','health')) {
            if ($null -eq $status.$section) {
                throw "Missing API section: $section"
            }
        }

        # Flatten the nested JSON into a host-side monitoring record.
        $record = [PSCustomObject][ordered]@{
            Timestamp = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
            SystemStatus = $status.security.system_status
            TemperatureC = $status.sensors.temperature_c
            TemperatureF = $status.sensors.temperature_f
            Humidity = $status.sensors.humidity
            Environment = $status.sensors.environment_status
            Mode = $status.security.mode
            PIRReady = $status.sensors.pir_ready
            Motion = $status.sensors.motion
            Alarm = $status.security.alarm_label
            SecurityAcknowledged = $status.security.security_acknowledged
            EnvironmentAcknowledged = $status.security.environment_acknowledged
            Network = $status.network.state
            IPAddress = $status.network.ip_address
            RSSI_dBm = $status.network.rssi
            UptimeSeconds = $status.logging.uptime_seconds
            EventsWritten = $status.logging.events_written
            FreeMemoryBytes = $status.health.free_memory_bytes
            RequestsServed = $status.http.requests_served
            IdleClosed = $status.http.idle_connections_closed
            HTTPTimeouts = $status.http.client_timeouts
            LoopErrors = $status.health.loop_errors
            SensorError = $status.sensors.sensor_error
            LoggerError = $status.logging.last_error
            NetworkError = $status.network.last_error
            HTTPError = $status.http.last_error
            DisplayError = $status.health.display_error
        }
    }
    catch {
        Write-Warning "API request failed: $($_.Exception.Message)"
        if ($Once) { exit 1 }
        Start-Sleep -Seconds $IntervalSeconds
        continue
    }

    # Color is determined by the appliance's reported system state.
    $color = switch ($record.SystemStatus) {
        'NORMAL'       { 'Green' }
        'WARNING'      { 'Yellow' }
        'CRITICAL'     { 'Red' }
        'INTRUSION'    { 'Red' }
        'ERROR'        { 'Magenta' }
        'MAINTENANCE'  { 'Cyan' }
        'INITIALIZING' { 'Cyan' }
        default        { 'White' }
    }
    Write-Host "`n[$($record.Timestamp)] $($record.SystemStatus)" -ForegroundColor $color
    $record | Format-List | Out-Host

    # Optional host-side history; no writes to the appliance.
    if ($CsvPath) {
        try {
            $record | Export-Csv -LiteralPath $CsvPath -Append `
                -NoTypeInformation -Encoding UTF8 -ErrorAction Stop
        }
        catch {
            Write-Warning "CSV write failed: $($_.Exception.Message)"
            if ($Once) { exit 1 }
        }
    }
    if (-not $Once) { Start-Sleep -Seconds $IntervalSeconds }
} while (-not $Once)
