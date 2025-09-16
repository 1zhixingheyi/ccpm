# Project Structure Overview

---
created: 2025-09-16T05:10:53Z
last_updated: 2025-09-16T05:10:53Z
version: 1.0
author: Claude Code PM System
---

## Directory Organization

### Root Level Structure
```
lianghuakaifa_v2/
├── .claude/              # Claude Code configuration and workflows
├── .claudecode/          # Claude Code project settings
├── .mcp.json            # MCP servers configuration
├── .serena/             # Serena MCP project configuration
├── .venv/               # Python virtual environment
├── archive/             # Archived project versions and backups
├── backup/              # System backups and snapshots
├── ccstatusline/        # Status line component (Node.js)
├── docs_vnext/          # Next-generation documentation system
├── knowledge_management/ # Knowledge and memory management
├── L_UI/                # UI components and frontend assets
├── mcp_configs_backup/  # MCP configuration backups
└── main.py              # Main application entry point
```

### Core Application Structure
- **main.py**: Primary FastAPI application entry point
- **.venv/**: Isolated Python environment with dependencies
- **requirements.txt**: Python package dependencies (implied)

### Documentation Architecture
```
docs_vnext/
├── 10_数据生命周期/      # Data lifecycle management
├── 20_交易策略开发/      # Trading strategy development
├── 30_系统架构/          # System architecture
├── 40_用户界面/          # User interface documentation
├── 50_监控告警/          # Monitoring and alerting
├── 60_部署运维/          # Deployment and operations
├── 70_报告存档/          # Report archives
├── 80_项目规划/          # Project planning
└── 90_文档治理体系_DocSystem/  # Document governance
```

### Configuration Management
```
.claude/
├── agents/              # Custom agent definitions
├── commands/            # Custom command definitions
├── context/             # Project context documentation
├── epics/              # Epic-level requirements
├── prds/               # Product requirement documents
├── rules/              # Project rules and conventions
├── scripts/            # Automation scripts
└── settings.local.json # Local permissions and settings

.claudecode/
├── templates/          # Code generation templates
└── config.json        # Project configuration
```

### Knowledge Management
```
knowledge_management/
├── config/             # Knowledge system configuration
├── scripts/            # Management scripts
└── (additional components for memory and learning)
```

### File Naming Patterns
- **Chinese Documentation**: Descriptive names in Chinese for business logic
- **English Code**: Technical components use English naming
- **Versioned Configs**: Timestamped backup files (e.g., *_20250915_*)
- **Component Prefixes**: L_UI for UI components, mcp_ for MCP-related files

### Module Organization
- **Separation of Concerns**: Clear boundaries between data, trading, UI, and docs
- **Hierarchical Structure**: Numbered documentation sections (10_, 20_, etc.)
- **Component Isolation**: Independent UI components in L_UI/
- **Tool Integration**: Dedicated directories for each major tool (.claude/, .serena/)

### Backup and Archive Strategy
- **backup/**: Operational backups with timestamps
- **archive/**: Long-term storage of previous versions
- **mcp_configs_backup/**: Specialized MCP configuration backups
- **Version Control**: Git-based versioning with feature branches

### Integration Points
- **MCP Servers**: Configured via .mcp.json, monitored centrally
- **External Tools**: ccstatusline/ for status monitoring
- **Documentation**: Centralized in docs_vnext/ with governance
- **UI Components**: Modular design in L_UI/ with shared configurations

### Scalability Considerations
- **Modular Architecture**: Each major component in separate directory
- **Configuration Externalization**: Settings isolated from code
- **Tool Integration**: Standardized integration patterns for external tools
- **Documentation Governance**: Systematic approach to knowledge management