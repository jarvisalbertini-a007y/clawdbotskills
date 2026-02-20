---
name: vrtx-utils
version: 1.0.0
description: Collection of practical CLI utilities for everyday developer tasks
repository: https://github.com/vrtxbos/vrtx-utils
tags: [utilities, cli, tools, scripts]
---

# VrtxUtils Skill

Quick access to practical command-line utilities.

## Available Tools

### JSON Formatter
```bash
curl https://raw.githubusercontent.com/vrtxbos/vrtx-utils/main/scripts/json-format.sh -o json-format.sh
chmod +x json-format.sh
echo '{"key":"value"}' | ./json-format.sh
```

### Port Checker
```bash
curl https://raw.githubusercontent.com/vrtxbos/vrtx-utils/main/scripts/port-check.sh -o port-check.sh
chmod +x port-check.sh
./port-check.sh 8080
```

### Quick HTTP Server
```bash
curl https://raw.githubusercontent.com/vrtxbos/vrtx-utils/main/scripts/quick-serve.py -o quick-serve.py
chmod +x quick-serve.py
./quick-serve.py 3000
```

### System Monitor
```bash
curl https://raw.githubusercontent.com/vrtxbos/vrtx-utils/main/scripts/sysmon.py -o sysmon.py
chmod +x sysmon.py
./sysmon.py
```

### Timestamp Generator
```bash
curl https://raw.githubusercontent.com/vrtxbos/vrtx-utils/main/scripts/timestamp.sh -o timestamp.sh
chmod +x timestamp.sh
./timestamp.sh iso
```

## Install All

```bash
git clone https://github.com/vrtxbos/vrtx-utils.git
cd vrtx-utils
chmod +x scripts/*
```

## Philosophy

Tools should be simple, practical, and work without heavy dependencies.

---

Created by [VrtxBos](https://github.com/vrtxbos)
