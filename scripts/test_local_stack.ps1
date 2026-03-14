param(
    [string]$ComposeFile = "docker-compose.agents.yml",
    [string]$BaseUrl = "http://localhost:8000",
    [string]$Question = "Explain vector databases in simple terms.",
    [int]$HealthTimeoutSeconds = 180,
    [switch]$SkipBuild,
    [switch]$LeaveRunning
)

$ErrorActionPreference = "Stop"

function Write-Step([string]$Message) {
    Write-Host "`n==> $Message" -ForegroundColor Cyan
}

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found in PATH."
    }
}

function Test-EnvKey([string]$Path, [string]$Key) {
    if (-not (Test-Path $Path)) {
        throw "Missing $Path. Create it with required keys before running this script."
    }
    $content = Get-Content -Raw $Path
    if ($content -notmatch "(?m)^\s*$Key\s*=\s*.+$") {
        throw "Missing or empty '$Key' in $Path."
    }
}

function Wait-ForHealth([string]$Url, [int]$TimeoutSeconds) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $res = Invoke-RestMethod -Method Get -Uri "$Url/health" -TimeoutSec 5
            if ($res.status -eq "ok") {
                return $true
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

$started = $false

try {
    Write-Step "Checking prerequisites"
    Require-Command "docker"

    if (-not (Test-Path $ComposeFile)) {
        throw "Compose file not found: $ComposeFile"
    }

    Test-EnvKey ".env" "GROQ_API_KEY"

    Write-Step "Starting containers"
    $composeArgs = @("compose", "-f", $ComposeFile, "up", "-d")
    if (-not $SkipBuild) {
        $composeArgs += "--build"
    }
    & docker @composeArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to start docker compose stack."
    }
    $started = $true

    Write-Step "Waiting for orchestrator health"
    if (-not (Wait-ForHealth -Url $BaseUrl -TimeoutSeconds $HealthTimeoutSeconds)) {
        throw "Timed out waiting for $BaseUrl/health"
    }
    Write-Host "Health check passed." -ForegroundColor Green

    Write-Step "Running pipeline smoke test"
    $payload = @{ question = $Question } | ConvertTo-Json -Compress
    $response = Invoke-RestMethod -Method Post -Uri "$BaseUrl/pipeline" -ContentType "application/json" -Body $payload -TimeoutSec 240

    $required = @("expert_technical", "expert_alternative", "critic_1", "critic_2", "revised_answer", "summary")
    foreach ($key in $required) {
        if (-not $response.PSObject.Properties.Name.Contains($key)) {
            throw "Pipeline response missing field: $key"
        }
        $value = [string]$response.$key
        if ([string]::IsNullOrWhiteSpace($value)) {
            throw "Pipeline field '$key' is empty."
        }
    }

    Write-Host "Smoke test passed." -ForegroundColor Green
    $summarySnippet = ([string]$response.summary)
    if ($summarySnippet.Length -gt 280) {
        $summarySnippet = $summarySnippet.Substring(0, 280) + "..."
    }
    Write-Host "Summary preview:" -ForegroundColor Yellow
    Write-Host $summarySnippet

    Write-Step "Current containers"
    & docker compose -f $ComposeFile ps
}
catch {
    Write-Error $_
    if ($started) {
        Write-Step "Recent logs (orchestrator)"
        & docker compose -f $ComposeFile logs --tail 120 orchestrator
    }
    exit 1
}
finally {
    if ($started -and -not $LeaveRunning) {
        Write-Step "Stopping containers"
        & docker compose -f $ComposeFile down
    }
}
