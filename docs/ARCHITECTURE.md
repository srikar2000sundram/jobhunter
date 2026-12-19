# jobbot architecture

jobbot is a local tool. Nothing runs in the cloud, and nothing is sent anywhere except to
Naukri and LinkedIn themselves (through a Chrome window you can see).

## 1. Big picture

```mermaid
flowchart TD
    subgraph Person["The person"]
        R[Resume PDF<br/>dropped in data/resume/]
        UI[Web page<br/>python interfaces/web/app.py]
        TERM[Terminal menu<br/>python interfaces/terminal.py]
    end

    subgraph Core["Core (Python)"]
        RP[core/resume_parser.py<br/>reads PDF, finds name, years, skills]
        PROF[(data/profile.yaml<br/>your facts and answers)]
        ANS[core/answers.py<br/>answers questions from the profile only]
        COM[core/common.py<br/>limits, pacing, logs, filters, browser]
        CFG[config.py]
    end

    subgraph Config["config/ (no code changes needed)"]
        S1[settings.yaml<br/>numbers, waits, port]
        S2[skills.yaml<br/>skill words, title ideas]
        S3[filters.yaml<br/>blocked words, patterns]
        S4[templates.yaml<br/>message wording]
        S5[sites.yaml<br/>URLs, selectors, button text]
    end

    subgraph Steps["Steps"]
        NK[sites/naukri.py<br/>search and apply]
        LI[sites/linkedin.py<br/>Easy Apply]
        CN[sites/connect.py<br/>connection requests]
        MS[sites/message.py<br/>resume messages]
        TR[services/tracker.py<br/>company-site todo list]
    end

    subgraph Out["Outputs (data/runs/)"]
        LOGS[(run CSV logs<br/>with links)]
        TODO[(company_site_jobs.csv)]
        STATE[(state.json<br/>daily counts, seen jobs)]
        CON[(contacts.json<br/>who was asked for which job)]
    end

    BR[[Chrome window<br/>Playwright, your own sign-in]]
    NAU((Naukri))
    LIN((LinkedIn))

    R --> RP --> PROF
    UI --> RP
    UI -->|starts| RUN[interfaces/runner.py]
    TERM --> Steps
    RUN --> Steps
    CFG --> Config
    Core --> CFG
    Steps --> CFG
    PROF --> ANS --> NK & LI
    PROF --> CN & MS
    NK & LI & CN & MS --> COM
    NK & LI & CN & MS --> BR
    BR <--> NAU
    BR <--> LIN
    NK & LI --> TR --> TODO
    NK & LI & CN & MS --> LOGS
    COM --> STATE
    CN --> CON --> MS
    UI -. reads .-> LOGS & TODO & PROF
```

## 2. One apply run (Naukri and LinkedIn)

```mermaid
sequenceDiagram
    actor P as Person
    participant App as jobbot
    participant Prof as data/profile.yaml
    participant B as Chrome (Playwright)
    participant Site as Naukri / LinkedIn

    P->>App: apply naukri limit=3
    App->>Prof: load profile (answers.reviewed must be true)
    App->>B: open site with saved sign-in
    B->>Site: check you are signed in
    App->>Site: search titles x cities, last 24 hours
    Site-->>App: job list
    loop each job
        App->>App: blocked words? relevant title? blocked company? already seen?
        App->>B: open job page
        alt only company site
            App->>App: save to company_site_jobs.csv
        else direct apply
            B->>Site: click Apply / Easy Apply
            loop each question
                Site-->>App: question text and options
                App->>Prof: find confirmed answer
                alt answer known
                    App->>B: fill it
                else unknown
                    App->>B: skip / close, never guess
                end
            end
            Site-->>App: result (applied / limit / quota)
        end
        App->>App: write CSV row with link, bump daily count
        App->>App: random pause
    end
    Note over App,Site: Stops at the daily cap, the site's quota or limit message, or Ctrl+C
```

## 3. Connection request and follow-up message

```mermaid
flowchart LR
    A[Easy Apply job found] --> B[Open job page<br/>read 'Meet the hiring team']
    B --> C{People found?}
    C -- no --> Z[next job]
    C -- yes --> D[Open profile]
    D --> E{Connect button?<br/>or More then Connect}
    E -- already connected / pending --> Z
    E -- yes --> F[Add note: role, company, job ID<br/>cut to note limit]
    F --> G[Send]
    G --> H[(contacts.json)]
    G --> L{Weekly limit message?}
    L -- yes --> STOP[Stop, do not work around]

    H --> I[Later: Message step<br/>newest connections]
    I --> J{Headline is HR, talent,<br/>manager, lead, director?}
    J -- no --> Z2[skip]
    J -- yes --> K{Resume already sent<br/>in thread?}
    K -- yes --> Z2
    K -- no --> M[Attach resume + message<br/>job ID version if in contacts.json,<br/>else plain version]
    M --> N[Send, log result]
```

## 4. Decision rules for a screening question

```mermaid
flowchart TD
    Q[Question text] --> N{Matches never-answer list?<br/>PAN, Aadhaar, DOB, password...}
    N -- yes --> SKIP[Skip]
    N -- no --> R{Your own rule<br/>answers.rules?}
    R -- yes --> ANSWER[Use your answer]
    R -- no --> C{CTC?} -- yes --> CT[expected / current from profile]
    C -- no --> NP{Notice period?} -- yes --> NPD[days from profile]
    NP -- no --> Y{Years of experience?} -- yes --> YS[total_years or skill_years<br/>unknown skill = skip]
    Y -- no --> YN{Relocate / city / hands-on?} -- yes --> YNA[Yes only if city or skill is in your profile]
    YN -- no --> SKIP
    CT & NPD & YS & YNA --> ANSWER
```

## 5. Files

| File | Role |
|---|---|
| `interfaces/terminal.py` | Terminal menu |
| `interfaces/web/app.py`, `interfaces/web/index.html` | Local web page (FastAPI, plain HTML) |
| `interfaces/runner.py` | Starts a step without a keyboard (used by the web page) |
| `core/resume_parser.py` | PDF to starter profile |
| `core/answers.py` | Question to answer, from the profile only |
| `sites/naukri.py`, `sites/linkedin.py` | Apply steps |
| `sites/connect.py`, `sites/message.py` | Connection requests, follow-up messages |
| `services/tracker.py` | Company-site-only jobs list |
| `core/common.py` | Paths, profile load/save, limits, pacing, logs, filters, browser launch |
| `config.py` + `config/*.yaml` | Every tunable value |
| `data/profile.yaml` | One person's facts (created by scan, never shared) |
| `data/runs/` | Logs, todo list, counters |
| `.browser_profile/` | Saved sign-in sessions (private) |

## 6. Where "nothing is hardcoded" lives

| You want to change | Edit |
|---|---|
| A website address, selector or button wording | `config/sites.yaml` |
| Waits, caps, number of pages, port | `config/settings.yaml` |
| Skill words the resume scan looks for, title ideas | `config/skills.yaml` |
| Blocked words, who to message, never-answer list, question wording | `config/filters.yaml` |
| Message and note text | `config/templates.yaml` |
| CTC, cities, years, answers, blocked companies | `data/profile.yaml` (or the Profile tab) |

A missing config key stops the program with a clear message instead of using a hidden default.
