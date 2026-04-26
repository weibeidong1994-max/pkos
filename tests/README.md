# PKOS 测试脚本目录

本目录包含 PKOS 项目的所有测试脚本，按测试类型分类组织。

---

## 📂 目录结构

```
tests/
├── cleanup/         # 清理相关测试
├── config/          # 配置相关测试
├── llm/             # LLM 相关测试
└── path/            # 路径相关测试
```

---

## 🧪 测试分类

### 1. 清理相关测试 (`cleanup/`)

测试系统清理和删除操作的脚本。

**测试脚本**：
- `test_after_cleanup.sh` - 清理后功能测试
- `test_skill_after_delete.sh` - Skill 删除后测试

**使用场景**：
- 验证删除操作后的系统功能
- 确保 Skill 删除不影响其他功能

**运行方式**：
```bash
cd /Users/weibeidong/Documents/code_projects/claudecode/pkos
./tests/cleanup/test_after_cleanup.sh
```

---

### 2. 配置相关测试 (`config/`)

测试系统配置和 LLM 配置的脚本。

**测试脚本**：
- `test_config.sh` - 配置测试
- `test_llm_config.sh` - LLM 配置测试

**使用场景**：
- 验证配置文件正确性
- 测试 LLM 配置更新

**运行方式**：
```bash
cd /Users/weibeidong/Documents/code_projects/claudecode/pkos
./tests/config/test_config.sh
./tests/config/test_llm_config.sh
```

---

### 3. LLM 相关测试 (`llm/`)

测试 LLM 模型性能和响应速度的脚本。

**测试脚本**：
- `test_llm_speed.sh` - LLM 速度测试
- `test_llm_speed_detailed.py` - LLM 详细速度测试

**使用场景**：
- 测试主模型和轻量模型的响应速度
- 对比不同模型的性能
- 监控 LLM API 调用情况

**运行方式**：
```bash
cd /Users/weibeidong/Documents/code_projects/claudecode/pkos
./tests/llm/test_llm_speed.sh
python3 tests/llm/test_llm_speed_detailed.py
```

**测试结果示例**：
```
主模型 (GLM-4.7): 平均 21.47 秒
轻量模型 (GLM-4.7-Flash): 平均 57.26 秒
```

---

### 4. 路径相关测试 (`path/`)

测试文件路径和存储路径的脚本。

**测试脚本**：
- `test_path_fix.sh` - 路径修复测试

**使用场景**：
- 验证文件保存路径正确性
- 测试路径修复后的功能

**运行方式**：
```bash
cd /Users/weibeidong/Documents/code_projects/claudecode/pkos
./tests/path/test_path_fix.sh
```

---

## 🚀 快速测试

### 运行所有测试

```bash
cd /Users/weibeidong/Documents/code_projects/claudecode/pkos

# 清理测试
./tests/cleanup/test_after_cleanup.sh

# 配置测试
./tests/config/test_config.sh

# LLM 测试
python3 tests/llm/test_llm_speed_detailed.py

# 路径测试
./tests/path/test_path_fix.sh
```

### 运行特定类型测试

```bash
# 只运行 LLM 测试
cd /Users/weibeidong/Documents/code_projects/claudecode/pkos
python3 tests/llm/test_llm_speed_detailed.py
```

---

## 📊 测试结果

测试结果通常会输出：

1. **服务状态** - 检查服务是否正常运行
2. **API 响应** - 测试 API 调用是否正常
3. **文件保存** - 验证文件是否保存到正确位置
4. **性能数据** - 记录响应时间和性能指标

---

## 🔧 测试环境

### 前置条件

1. **服务运行**：PKOS 服务已启动
   ```bash
   ./scripts/start.sh
   ```

2. **依赖安装**：Python 依赖已安装
   ```bash
   pip install -r requirements.txt
   ```

3. **配置正确**：配置文件已正确配置
   ```bash
   cat config/config.yaml
   ```

### 测试检查

在运行测试前，建议检查：

- ✅ 服务是否运行：`curl http://localhost:8001/health`
- ✅ 配置是否正确：`cat config/config.yaml`
- ✅ 数据目录是否存在：`ls -la data/`

---

## 📝 新增测试

### 添加新测试脚本

1. **确定分类**：根据测试类型选择合适的子目录
2. **创建脚本**：编写测试脚本
3. **添加说明**：在本 README 中添加测试说明
4. **设置权限**：`chmod +x tests/分类/测试脚本.sh`

### 测试脚本模板

```bash
#!/bin/bash

echo "=========================================="
echo "测试名称"
echo "=========================================="
echo ""

echo "1. 检查服务状态..."
curl -s http://localhost:8001/health | python3 -m json.tool
echo ""

echo "2. 执行测试..."
# 测试代码

echo ""
echo "=========================================="
echo "测试完成！"
echo "=========================================="
```

---

## 📚 相关资源

- [项目主 README](../README.md) - 项目总体说明
- [文档目录](../docs/README.md) - 文档说明
- [配置文件](../config/config.yaml) - 系统配置

---

**测试脚本总数**: 7 个  
**测试分类**: 4 个  
**最后更新**: 2026-04-08
