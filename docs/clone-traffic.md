# Repository clone history

The scheduled workflow collects GitHub's rolling 14-day daily clone counts at 02:37 UTC and supports manual runs. It uses the Contents API rather than checking out the repository.

## Enable

1. Create a fine-grained personal access token restricted to this repository with **Administration: Read-only** (required by the traffic endpoint).
2. Add it as the repository Actions secret `TRAFFIC_TOKEN` (Settings > Secrets and variables > Actions). Never commit the token.
3. Merge the workflow to main and run **Track repository clones** manually under Actions.
4. Check the run summary and `.github/metrics/clone-history.json`. The workflow uses its own GITHUB_TOKEN with contents: write; branch protection or Actions policy may prevent writing to main. Do not weaken branch protection just to enable metrics.

## Data interpretation

This repository is public: the committed metrics and run summaries are public. The file contains daily reported counts, daily unique counts, captured totals, the most recent API window and unconfirmed completed dates. Overlapping days are replaced, not added twice. Today's UTC count is provisional. Absent dates may represent zero clones or missing observations, so they are not automatically reported as zero. Earlier data outside the API retention window cannot be recovered unless archived elsewhere. Captured totals are not necessarily totals since repository creation. Daily unique counts cannot be summed to compute lifetime unique cloners.

Check failed or missed runs promptly; gaps beyond the rolling retention window may be unrecoverable. Renew the PAT before expiration. GitHub may disable scheduled workflows after 60 days of inactivity in public repositories; check Actions if collection stops.

API documentation: https://docs.github.com/en/rest/metrics/traffic#get-repository-clones
