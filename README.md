# Cloud Native AI - Exercises

*Tom Berger, HTWG*

## Exercises

Exercise results are found in [exercises/](exercises/index.md).

## Architecture

### Services
- **ollama:** loads the model and offers an OpenAI-compatible API
- **modell-laden:** runs on setup and downloads two models through ollama
- **app:** the actual python app to run and utilize the model

### Model Interaction

The app connects to the ollama service through the docker network and requests the completions from the model provided as `LLM_MODEL` in the environment variables.

## Startup

Expects a `.env` file similar to `env.example` in the project root.

```sh
docker compose run --rm app <any python script in app/>

// example:
docker compose run --rm app einordnen.py
```

## Startup in Kubernetes (Exercise 4)

From exercise 4 on, the campus assistant runs in a local [kind](https://kind.sigs.k8s.io/) cluster in the namespace `campus`: llama-server as model server, Valkey as shared state store, the MCP server and the orchestrator as web service (`campus-api`), each with two replicas.

### Prerequisites

- Docker Desktop with at least **8 GB** memory (Settings → Resources) and about 5 GB free disk space
- `kind` and `kubectl`
- Python 3.9+ on the host (only for `app/frag.py` and `messen/messen.py`, standard library only)

All following commands are run from `content-ex-4/`.

```sh
cd content-ex-4
```

### 1. Cluster and namespace

Create the cluster once (skip if `kind get clusters` already lists `cnai`):

```sh
kind create cluster --name cnai
```

```sh
kubectl config use-context kind-cnai
kubectl apply -f k8s/00-namespace.yaml
kubectl config set-context --current --namespace=campus    # all following commands without -n campus
```

### 2. Secret

The model server requires an API key. It is never stored in the repository; generate a random value and store it as a Secret:

```sh
kubectl create secret generic llm-key --from-literal=LLM_API_KEY="$(openssl rand -hex 24)"
```

### 3. Download the model

PVC and download job for Qwen2.5-3B-Instruct (GGUF, Q4_K_M, pinned revision and checksum). Takes a few minutes, the file is 2.0 GB.

```sh
kubectl apply -f k8s/10-modelle.yaml
kubectl wait --for=condition=complete job/modell-download --timeout=20m
```

### 4. Build and load images

The images are built locally and loaded into the kind node (no registry). The tags must match the manifests.

```sh
docker build -t cnai-app:4.2 app
docker build -t cnai-campus-mcp:4.1 campus_mcp
kind load docker-image cnai-app:4.2 cnai-campus-mcp:4.1 --name cnai
```

### 5. Apply the manifests

Model server and state store first, then configuration, MCP server and API:

```sh
kubectl apply -f k8s/20-modell.yaml -f k8s/30-zustand.yaml
kubectl apply -f k8s/40-campus-config.yaml
kubectl apply -f k8s/50-campus-mcp.yaml -f k8s/60-campus-api.yaml
kubectl rollout status deployment/modell --timeout=5m
kubectl rollout status deployment/zustand
kubectl rollout status deployment/campus-mcp
kubectl rollout status deployment/campus-api
kubectl get pods
```

Expected: `modell` and `zustand` with one pod each, `campus-mcp` and `campus-api` with two pods each, all `1/1 Running`.

### 6. Check

Replica test inside the cluster (must pass 8 of 8 checks; if the second check fails because the model did not call `raum_buchen`, just run it again):

```sh
kubectl apply -f k8s/70-replika-test.yaml
kubectl logs -f job/replika-test
kubectl delete job replika-test                          # before every new run
```

Ask the assistant from the host:

```sh
kubectl port-forward service/campus-api 8001:8001        # separate terminal
python app/frag.py --health
python app/frag.py --sitzung kim "Ist O-108 am Freitag um 14 Uhr frei?"
python app/frag.py --sitzung kim --bestaetigen           # if a booking waits for confirmation
```

### Reset

```sh
kubectl exec deployment/zustand -- valkey-cli flushall   # only delete sessions, memory and bookings
kubectl delete namespace campus                          # delete everything, including the downloaded model
```

