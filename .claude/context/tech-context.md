# Technical Context & Dependencies

---
created: 2025-09-16T05:10:53Z
last_updated: 2025-09-16T05:10:53Z
version: 1.0
author: Claude Code PM System
---

## Primary Technology Stack

### Backend Framework
- **Python**: Primary development language
- **FastAPI**: Web framework (main.py entry point)
- **Virtual Environment**: .venv/ for dependency isolation
- **Uvicorn**: ASGI server for FastAPI applications

### MCP Server Infrastructure
```json
Configured MCP Servers (7 active):
├── GitHub: Code version management and CI/CD integration
├── filesystem: File system operations within project boundaries
├── context7: Documentation lookup and library support
├── sequential-thinking: Structured reasoning and analysis
├── Memory: Official memory management for persistence
├── Puppeteer: Browser automation and web scraping
└── playwright: Advanced browser testing and automation
```

### Development Tools Integration

#### Serena MCP
- **Language**: Python project configuration
- **Features**: Semantic code analysis, symbol operations, project memory
- **Configuration**: .serena/project.yml
- **Tools**: 25+ specialized tools for code manipulation

#### CCPM (Claude Code PM)
- **Purpose**: Project management and workflow automation
- **Features**: PRD→Epic→Issues workflow, parallel agent execution
- **Commands**: /context:*, /testing:*, /pm:*
- **Documentation**: Comprehensive agent system for context optimization

#### SuperClaude Framework
- **Location**: Global configuration C:\Users\liuyan\.claude\
- **Features**: Business expert panels, multiple execution modes
- **Components**: Brainstorming, Introspection, Task Management, Token Efficiency

### Frontend Technologies
```
ccstatusline/
├── Node.js: JavaScript runtime for status monitoring
├── package.json: Node.js dependencies
└── (Status line component for real-time monitoring)

L_UI/
├── UI Components: Modular frontend components
├── ui-components-config.json: Component configurations
└── (Modern UI framework integration)
```

### Database & Storage
- **Configuration**: Unified knowledge configuration in knowledge_management/
- **Memory Systems**: Official MCP Memory server + project-specific memory
- **File Storage**: Filesystem MCP for secure file operations
- **Backup Systems**: Automated backup with timestamp tracking

### Development Environment
```yaml
Environment Setup:
  Python Virtual Environment: .venv/
  Working Directory: E:/AI/code_2/lianghua/lianghuakaifa_v2
  Git Repository: git@github.com:1zhixingheyi/lianghuakaifa_v3.git
  Current Branch: main

MCP Configuration:
  Max Concurrent Servers: 6
  Memory Limit: 1000MB
  Auto Cleanup: Enabled
  Restart on Failure: Enabled
  Log Level: INFO
```

### External Integrations
- **GitHub**: Personal access token configured for repository operations
- **Browser Automation**: Puppeteer and Playwright for testing and data collection
- **Documentation**: Context7 for official library documentation access
- **File System**: Restricted access to project directory only

### Development Workflow Tools
```bash
Automation Scripts:
  Database Startup: scripts/database_startup/start_all_databases.bat
  MCP Health Monitor: knowledge_management/scripts/mcp_health_monitor.py
  Documentation Sync: docs_vnext/.../mcp_import_docs.py

Custom Commands:
  /dev-start: Launch development server
  /dev-db: Start database services
  /mcp-status: Check MCP server health
  /mcp-sync: Synchronize documentation
```

### Quality Assurance
- **Testing Framework**: Planned comprehensive testing with /testing:* commands
- **Code Analysis**: Serena MCP for semantic analysis and refactoring
- **Browser Testing**: Playwright for end-to-end testing
- **Documentation**: Automated documentation generation and governance

### Security Configuration
```yaml
Access Controls:
  File System: Limited to project directory
  GitHub Access: Personal token with repository scope
  MCP Servers: Isolated execution environments
  Local Permissions: Configured via .claude/settings.local.json
```

### Performance Monitoring
- **MCP Health Monitoring**: 5-minute intervals, memory threshold alerts
- **Resource Management**: Memory limits and process count monitoring
- **Auto-restart**: Failed MCP servers automatically restarted
- **Logging**: Centralized logging with configurable levels

### Backup & Recovery
- **Configuration Backups**: Automated MCP config backups with timestamps
- **Project Snapshots**: Comprehensive backup system in backup/
- **Version Control**: Git-based source control with remote repository
- **Recovery Scripts**: Automated restore capabilities

### Scalability Considerations
- **Modular MCP Architecture**: Independent server components
- **Resource Monitoring**: Memory and process limits with alerting
- **Configuration Management**: Externalized settings for environment flexibility
- **Tool Integration**: Standardized integration patterns for new tools