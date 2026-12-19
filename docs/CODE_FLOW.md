# How the code flows, end to end

Read this after [MANUAL.md](MANUAL.md). Each box names the file; each file has its own page under [features/](features/).

## 1. The layers (who may call whom)

```mermaid
flowchart TD
    subgraph UI[interfaces: how a person uses it]
        T[terminal.py<br/>text menu]
        W[web/app.py + index.html<br/>local web page]
        R[runner.py<br/>background runner]
        A[agent_cli.py<br/>JSON for AI agents]
        RC[refresh_cli.py<br/>headline schedule]
    end
    subgraph SITES[sites: one file per website action]
        N[naukri.py]
        L[linkedin.py]
        C[connect.py]
        M[message.py]
        PR[profile_refresh.py]
    end
    subgraph CORE[core: no website code]
        RP[resume_parser.py]
        PS[profile_store.py]
        AN[answers.py]
        AI[ai.py optional]
        CM[common.py<br/>log, counters, pauses, browser]
    end
    SV[services/tracker.py<br/>company-site list]
    CFG[config.py + config/*.yaml<br/>paths.py + .env<br/>constants.py, prompts.py]
    T --> R
    W --> R
    R --> N & L & C & M & PR
    A --> PS
    RC --> PR
    N & L --> AN --> AI
    N & L --> SV
    N & L & C & M & PR --> CM
    PS --> RP
    N & L & C & M & AN & CM & PS --> CFG
```
Rule: `core` never imports `sites`; `sites` use `core`; `interfaces` use both.

## 2. From resume to profile

```mermaid
sequenceDiagram
    participant P as Person
    participant UI as UI / terminal / agent
    participant PS as profile_store
    participant RP as resume_parser
    participant FS as data/profile.yaml
    P->>UI: drop or upload resume PDF
    UI->>PS: ensure_fresh() / scan(pdf, old profile)
    PS->>RP: build_profile(pdf)
    RP-->>PS: roles, skills, years, city
    PS->>PS: keep fields the person edited, refresh the rest
    PS->>FS: save profile (+ meta.baseline, meta.edited)
    P->>UI: fills CTC, notice, cities, ticks "answers are true"
    UI->>PS: save() marks what changed
```

## 3. One real run (Naukri example)

```mermaid
flowchart TD
    S[apply naukri limit=3] --> G{answers reviewed<br/>or dry run?}
    G -- no --> X[refuse]
    G -- yes --> B[launch Chrome with saved sign-in]
    B --> SI{signed in?}
    SI -- no --> X2[stop: run login first]
    SI -- yes --> Q[search_urls: titles x locations]
    Q --> J[for each new job]
    J --> F{blocked or irrelevant?}
    F -- yes --> LG[log skip, mark seen]
    F -- no --> AP[open job, click Apply]
    AP --> R{result}
    R -- chat questions --> AN[Answers: rules first, never-answer list, optional AI]
    AN --> CH[answer or skip each question]
    R -- company site only --> TR[tracker.add]
    R -- quota message --> STOP[stop for the day]
    CH --> LG2[RunLog row + counter + pause]
    LG --> J
    LG2 --> J
```

## 4. Answering a screening question

```mermaid
flowchart LR
    Q[question] --> N1{never-answer list?}
    N1 -- yes --> SK[skip]
    N1 -- no --> RL{your own rule?}
    RL -- yes --> A1[that answer]
    RL -- no --> K{CTC, notice, years,<br/>relocation, city, hands-on}
    K -- matched --> A2[value from profile]
    K -- no --> AIQ{AI mode on?}
    AIQ -- no --> SK
    AIQ -- yes --> V[ask own AI, accept only Yes/No/number/listed option]
    V -- valid --> A3[use it]
    V -- else --> SK
```

## 5. Start-up and where files go

| Moment | What happens |
|---|---|
| start any interface | `paths.py` reads `.env`; `profile_store.ensure_fresh()` re-reads a new/changed resume |
| during a run | `common.RunLog` writes `data/runs/<time>_<site>.csv`; `state.json` keeps today's counters and seen ids |
| company-site job found | row added to `data/runs/company_site_jobs.csv` |
| profile saved | `profile_store.save()` records which fields differ from the resume |
| headline refresh | `data/refresh.log` and `data/headline_a.txt` |

## 6. Adding something new
- New website action: new file in `sites/` with `run(ctx, prof, limit=None, dry=False)` returning a `RunLog`; add selectors to `config/sites.yaml`, register it in `interfaces/terminal.py`.
- New question type: add a pattern in `config/filters.yaml > question_patterns` and a branch in `core/answers.py`, with a test.
- New text for the person: `prompts.py`. New fixed value: `constants.py`. New tunable number: `config/settings.yaml`.
