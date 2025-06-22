**Want Cloud Run to run your analytics-audit agent only when you kick off a job—and cost £0 the rest of the day?**
Build one small container that bundles your ADK-Python orchestrator **and** Playwright + MCP, deploy it with **`--min-instances=0`**, and fire it on demand from Cloud Scheduler or Cloud Run Jobs.  The service will scale to zero after roughly 15 minutes of idle time, so you’re billed only for the seconds each audit is executing.  Cold starts are the main trade-off (5-30 s for a headless-browser image), but you can tame them with a lean base image, higher concurrency, and, if latency ever matters more than pennies, a single warm spare (`--min-instances=1`) during business hours.

---

## 1 Prerequisites

| Step                        | Command / action                                                                                                                    | Why                                                            |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| **Install CLI & log in**    | `gcloud components install gcloud beta`; `gcloud auth login`                                                                        | Gives you the `gcloud run`, `builds`, and `scheduler` commands |
| **Create / select project** | `gcloud projects create audit-agent && gcloud config set project audit-agent`                                                       | You need an isolated billing scope.                            |
| **Enable required APIs**    | `gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com cloudscheduler.googleapis.com` | Cloud Run, builds, image store, and cron trigger               |

The free tier already includes **2 M requests + 180 k vCPU-s + 360 k GiB-s every month**.

---

## 2 Containerise the agent

### 2.1 Dockerfile (Python + Playwright + MCP)

```dockerfile
# ---- build stage ----
FROM python:3.12-slim AS builder
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN apt-get update && apt-get install -y --no-install-recommends \
        libnss3 libatk1.0-0 libx11-xcb1 libxcomposite1 libxdamage1 libxrandr2 \
        libgbm1 libgtk-3-0 libasound2 xvfb && \
    pip install --upgrade pip
# install project
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN playwright install --with-deps chromium

# ---- runtime stage ----
FROM gcr.io/distroless/python3-debian12
COPY --from=builder /app /app
COPY --from=builder /ms-playwright /ms-playwright
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright PORT=8787
WORKDIR /app
EXPOSE 8787
ENTRYPOINT ["python","-m","audit_agent"]
```

*Bundling the browsers in the image avoids downloading 100 MB on every start, trimming cold-start time and removing the need for root permissions at runtime*.

### 2.2 Build & push

```bash
REGION=us-central1
gcloud artifacts repositories create audit-repo \
       --repository-format=docker --location=$REGION
gcloud builds submit --tag $REGION-docker.pkg.dev/$(gcloud config get-value project)/audit-repo/audit-mcp:latest
```

Cloud Build stores the image in Artifact Registry and costs nothing inside the free quotas.

---

## 3 Deploy to Cloud Run with **scale-to-zero**

```bash
gcloud run deploy audit-mcp \
  --image=$REGION-docker.pkg.dev/$(gcloud config get-value project)/audit-repo/audit-mcp:latest \
  --region=$REGION \
  --platform=managed \
  --port=8787 \
  --cpu=1 --memory=512Mi \
  --concurrency=20 \
  --timeout=900 \
  --min-instances=0 \
  --max-instances=3 \
  --allow-unauthenticated
```

* `--min-instances=0` keeps the service at zero when idle, so **no CPU/RAM is billed**.
* The default autoscaler spins up new instances only while requests queue, then idles after ≈15 min.
* 512 MiB is enough for Chromium if you mount `/dev/shm` inside the image; raise to 1 GiB if you hit “shared memory” crashes.
* Setting `concurrency=20` lets one warm instance serve multiple parallel audits, cutting further cold starts.

---

## 4 Trigger sporadic audits

### 4.1 HTTP Cron with Cloud Scheduler

```bash
gcloud scheduler jobs create http audit-nightly \
  --schedule "0 2 * * *" --time-zone "Europe/London" \
  --uri https://audit-mcp-xxxx-uc.a.run.app/discover_and_run \
  --http-method POST \
  --oidc-service-account-email audit-scheduler@$(gcloud config get-value project).iam.gserviceaccount.com
```

Cloud Scheduler securely signs the call with OIDC and wakes the service just for that run.

### 4.2 (Alternative) Cloud Run Jobs

If your audit is batch-style rather than always-on HTTP, package it as a **Job**; Cloud Run Jobs start, run to completion, and shut down, still benefitting from the same free tier.

---

## 5 Cold-start latency: what to expect

| Stage                                     | Typical time | Notes                                                       |
| ----------------------------------------- | ------------ | ----------------------------------------------------------- |
| Platform & networking                     | 0.5-1 s      | Cloud Run sidecar pulls the sandbox                         |
| Image pull (cached in region)             | 0-3 s        | Subsequent starts often hit GCR cache                       |
| Container boot & Python import            | 1-4 s        | Distroless base keeps this small                            |
| Playwright launch (`chromium --headless`) | 3-20 s       | Depends on CPU and fonts loaded                             |
| **Observed cold start**                   | **5-30 s**   | Heavy images trend higher; Reddit tests show 7-15 s typical |

### Mitigation levers

* **Keep the image lean** – distroless or `python:3.12-slim` removes 100 MB+ of build tools, shaving seconds off startup.
* **Bundle browsers** – avoids the Playwright download step that blocks boot.
* **Raise concurrency** – the first request pays the cold start; the next 19 share the warm instance.
* **Timed warm spare** – schedule `gcloud run services update audit-mcp --min-instances=1` between 08:00-18:00 then set back to 0 at night; each idle vCPU-second costs only \$0.000024, ≈ \$7/month if you keep one 1 vCPU instance warm 40 h/week.
* **Choose the nearest region** to your scheduler to eliminate cross-zone latency.

Google also documents that setting a non-zero min-instance “reduces cold starts, with a higher billing implication”, so apply it only when latency trumps cost.

---

## 6 Clean-up

```bash
gcloud run services delete audit-mcp
gcloud artifacts repositories delete audit-repo --location=$REGION
gcloud scheduler jobs delete audit-nightly
```

Deleting releases reserved Google resources; the project incurs no further charges.

---

### Outcome

With the above configuration you’ll:

* Pay **nothing while no audits are running**—Cloud Run’s free tier easily covers a few hundred 2-minute journeys per month.
* Spin up automatically on demand via Scheduler or Jobs.
* Contain cold-start hits to one request every 15 min, and minimise them with a slim image and high concurrency.

That achieves true “scale-to-zero” economics while keeping the setup effort to three CLI commands and one Docker build. ([Google Cloud][1], [Google Cloud][2], [Reddit][3], [Google Cloud][4], [GitHub][5], [Google Cloud][6], [Google Cloud][7], [Google Cloud][8], [GitHub][9])

[1]: https://cloud.google.com/run/docs/deploying?utm_source=chatgpt.com "Deploying container images to Cloud Run - Google Cloud"
[2]: https://cloud.google.com/run/pricing?utm_source=chatgpt.com "Cloud Run pricing"
[3]: https://www.reddit.com/r/googlecloud/comments/yp9yjg/shouldnt_cloud_run_instance_reliably_scale_from/?utm_source=chatgpt.com "Shouldn't cloud run instance reliably scale from zero ... - Reddit"
[4]: https://cloud.google.com/run/docs/troubleshooting?utm_source=chatgpt.com "Troubleshoot Cloud Run issues - Google Cloud"
[5]: https://github.com/aurelienlair/google-cloud-playwright?utm_source=chatgpt.com "aurelienlair/google-cloud-playwright - GitHub"
[6]: https://cloud.google.com/run/docs/triggering/using-scheduler "Running services on a schedule  |  Cloud Run Documentation  |  Google Cloud"
[7]: https://cloud.google.com/run/docs/tips/python?utm_source=chatgpt.com "Optimize Python applications for Cloud Run"
[8]: https://cloud.google.com/run/docs/configuring/concurrency?utm_source=chatgpt.com "Set maximum concurrent requests per instance - Google Cloud"
[9]: https://github.com/browserless/chrome/issues/10?utm_source=chatgpt.com "Problem with docker run option --shm-size=1gb · Issue #10 - GitHub"
