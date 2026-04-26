# PKOS 文档目录

本目录包含 PKOS 项目的所有文档，按类型分类组织。

---

## 📂 目录结构

```
docs/
├── config/          # 配置相关文档
├── reports/         # 报告文档
├── integration/     # 集成文档
└── plans/           # 规划文档
```

---

## 📋 文档分类

### 1. 配置相关文档 (`config/`)

存放与系统配置相关的文档。

**文档列表**：
- `LLM_CONFIG.md` - LLM 配置文档
- `LLM_CONFIG_UPDATE.md` - LLM 配置更新报告
- `LLM_PROVIDER_UPDATE_AND_TEST.md` - Provider 更新和测试报告

**适用场景**：
- 查看当前 LLM 配置
- 了解配置变更历史
- 配置优化建议

---

### 2. 报告文档 (`reports/`)

存放各类操作报告和问题修复报告。

**文档列表**：
- `OLD_FOLDERS_CLEANUP_REPORT.md` - 老文件夹删除报告
- `PATH_FIX_REPORT.md` - 路径修复报告
- `REFACTOR_REPORT.md` - 重构报告
- `SKILLS_MD_DELETE_TEST.md` - Skill 删除测试报告
- `SKILL_UPDATE_COMPLETE.md` - Skill 更新完成报告
- `WORKSPACE_SKILLS_UPDATE.md` - Workspace Skills 更新报告

**适用场景**：
- 查看系统变更历史
- 了解问题修复过程
- 回顾重构过程

---

### 3. 集成文档 (`integration/`)

存放与外部系统集成的相关文档。

**文档列表**：
- `OPENCLAW_CONFIG_UPDATE.md` - OpenClaw 配置更新
- `OPENCLAW_SKILL.md` - OpenClaw Skill 文档
- `OPENCLAW_SKILL_V2.md` - OpenClaw Skill V2 文档

**适用场景**：
- 了解 OpenClaw 集成方式
- 配置 OpenClaw 接口
- Skill 开发参考

---

### 4. 规划文档 (`plans/`)

存放系统规划和迭代方案文档。

**文档列表**：
- `PKOS系统迭代方案.md` - PKOS 系统迭代方案

**适用场景**：
- 了解系统发展方向
- 参考迭代计划
- 制定开发计划

---

## 🔍 快速查找

### 我想了解...

- **LLM 配置** → [config/LLM_CONFIG.md](config/LLM_CONFIG.md)
- **配置变更历史** → [config/](config/)
- **系统重构** → [reports/REFACTOR_REPORT.md](reports/REFACTOR_REPORT.md)
- **问题修复** → [reports/](reports/)
- **OpenClaw 集成** → [integration/](integration/)
- **系统规划** → [plans/PKOS系统迭代方案.md](plans/PKOS系统迭代方案.md)

---

## 📝 文档规范

### 新增文档时

1. **确定分类**：根据文档类型选择合适的子目录
2. **命名规范**：使用清晰、描述性的文件名
3. **更新索引**：在本 README 中添加文档说明

### 文档命名建议

- 配置文档：`*_CONFIG*.md`
- 报告文档：`*_REPORT.md` 或 `*_UPDATE.md`
- 集成文档：`*_INTEGRATION*.md` 或 `*_SKILL*.md`
- 规划文档：`*_PLAN*.md` 或 `*_方案.md`

---

## 📚 相关资源

- [项目主 README](../README.md) - 项目总体说明
- [测试文档](../tests/README.md) - 测试脚本说明
- [配置文件](../config/config.yaml) - 系统配置

---

**文档整理时间**: 2026-04-08  
**文档总数**: 13 个  
**分类数量**: 4 个
