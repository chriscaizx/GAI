# Teacher User Guide

### Start

Install Python 3.13 and (if rebuilding the interface) Node.js/npm. Unzip and open a terminal in the ACF folder. Run the commands in [README](../README.md). The compiled web assets are included; npm is optional if you want to use them unchanged. Start `GAI_PORT=8817 python run.py` and open http://127.0.0.1:8817/.

### Without an API

Click **China demo** or **US demo** on the homepage. The banner gives the genuine historical research date. The portfolio history is synthetic and the archived research does not represent today's investment recommendation. The report shows the profile, recommended allocation, five asset views, executive summary, macro outlook, risk factors, and expandable sources and audit. No model request is made when opening these examples.

### With your own API

Open **AI Model Settings**. Select OpenAI or OpenAI-compatible. Enter the HTTPS base URL (e.g. `https://api.openai.com/v1` for OpenAI), your key and an enabled Chat Completions model ID. For compatible providers, enter their documented base without the trailing `/chat/completions`. The backend rejects private/loopback destinations, redirects and invalid TLS. Only specific public HTTPS Chat Completions is supported; Responses-only or proprietary agent endpoints are outside this prototype.

Use **Test Connection** to verify a small structured response. Test uses your credentials and may consume quota. **Save / Apply Settings** stores only an in-memory configuration and performs no inference request. For multiple models, expand Advanced and select individual assignments. Leave fields blank to inherit default settings; specify a separate key for a different base URL. CIO planning and final writing share the assignment. You may test a selected role from the role selector. Keys are not returned via API or saved in files or browser storage. **Clear Settings** disables custom research and clears credentials. Re-enter settings after closing the server.

### Run an allocation

Click Start Your Allocation Analysis. Choose China or United States, hypothetical principal, target, risk, time horizon, asset classes and optional constraints. Submit once and follow the research desk. The server validates and saves progress. When a valid report is available, the workflow transitions to results. Review the allocation donut, scenario details, reasoning, source dates, and risks before drawing any investment conclusion.

### Troubleshooting

- No API configuration: use the archived demos or configure your own model.
- Authentication, quota, timeout or invalid JSON: check the endpoint and model permissions. After a paused run, **Resume** reuses saved stages and requires the appropriate custom API configuration. A model can still fail to satisfy its contract.
- Market data unavailable: the homepage labels unavailable data. Without an iFinD account the course prototype remains usable. Private research market mode is not required for the demos.
- Risk model unavailable: the system labels its basic local risk factors. Hard financial failures prevent delivery.
- Expired or changed snapshot: start a new study. Already-completed archived examples remain available.
- No public deployment is included. Use the loopback URL.
