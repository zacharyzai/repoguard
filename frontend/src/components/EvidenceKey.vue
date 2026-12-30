<template>
  <details class="keyGuide">
    <summary>Evidence guide</summary>
    <dl>
      <dt><span class="tag tool">Tool-detected</span></dt>
      <dd>Ruff reported a rule at a location. Impact still needs review.</dd>
      <dt><span class="tag suspect">Model-suspected</span></dt>
      <dd>An unverified claim from the local model.</dd>
      <dt><span class="tag verified">Verified</span></dt>
      <dd>A specific claim has matching deterministic evidence.</dd>
      <dt><span class="tag missed">Not reproduced</span></dt>
      <dd>The reported behavior did not recur in the check.</dd>
      <dt><span class="tag uncertain">Inconclusive</span></dt>
      <dd>Available evidence cannot settle the claim.</dd>
      <dt><span class="tag failed">Validation failed</span></dt>
      <dd>The check or its cleanup failed.</dd>
    </dl>
    <p>
      Status definitions only. Claim validation is a separate CLI action. This
      dashboard receives Ruff results and an unverified model report.
    </p>
  </details>
</template>
