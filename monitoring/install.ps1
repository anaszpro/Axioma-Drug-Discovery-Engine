[CmdletBinding()]
param(
    [string]$Context = 'kind-axioma',
    [string]$Kubeconfig
)

$ErrorActionPreference = 'Stop'
$configArgs = @()
if ($Kubeconfig) {
    $configArgs = @('--kubeconfig', $Kubeconfig)
}

$chart = 'oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack'
$values = Join-Path $PSScriptRoot 'prometheus-values.yaml'
helm upgrade --install axioma-monitoring $chart --version 92.10.0 `
    --kube-context $Context @configArgs --namespace monitoring --create-namespace `
    --values $values --wait --timeout 8m
if ($LASTEXITCODE -ne 0) { throw 'Installing the Prometheus stack failed.' }

kubectl --context $Context @configArgs apply -k $PSScriptRoot
if ($LASTEXITCODE -ne 0) { throw 'Applying the Axioma monitoring resources failed.' }

kubectl --context $Context @configArgs -n monitoring rollout status statefulset/loki --timeout=5m
if ($LASTEXITCODE -ne 0) { throw 'Loki did not become ready.' }

kubectl --context $Context @configArgs -n monitoring rollout status deployment/alloy --timeout=5m
if ($LASTEXITCODE -ne 0) { throw 'Alloy did not become ready.' }
