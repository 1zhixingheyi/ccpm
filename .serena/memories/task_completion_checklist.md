# Task Completion Checklist

## Before Implementation
- [ ] Read requirements thoroughly (.claude/epics/requirements/001.md)
- [ ] Examine existing code structure (L_SERVICE/requirements_engine)
- [ ] Plan implementation with TodoWrite for >3 step tasks
- [ ] Create feature branch: `git checkout -b issue-2-multi-source-extraction`

## During Implementation
- [ ] Follow five-layer architecture principles
- [ ] Implement complete functionality (no partial features)
- [ ] Add comprehensive Chinese docstrings
- [ ] Use proper type hints for all functions
- [ ] Handle errors gracefully with logging
- [ ] Create unit tests for each new function

## Code Quality Checks
- [ ] `make format` - Format code with black + isort
- [ ] `make type-check` - Type checking with mypy
- [ ] `make lint` - Code quality checks
- [ ] `make test-unit` - Unit tests pass
- [ ] Coverage >85% for new code

## Before Commit
- [ ] All tests pass: `make test`
- [ ] Clean workspace (remove temp files)
- [ ] Commit message format: "Issue #2: [specific change description]"
- [ ] Verify on correct feature branch

## Final Validation
- [ ] Integration test with sample JSONL file
- [ ] Performance test (single file <2s, batch <100 files)
- [ ] Memory usage validation (<500MB)
- [ ] Error handling verification