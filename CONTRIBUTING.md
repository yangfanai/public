# Contributing

感谢你改进 Public Agent Suite。每个产品必须继续保持可单独安装、可单独验证和无跨包硬依赖。

## Development

1. 从`main`创建分支。
2. 只修改与问题直接相关的产品和公共 Schema。
3. 若更改输入、输出或状态字段，同步更新模板、示例、Schema和测试。
4. 运行完整验证：

```bash
python3 scripts/validate_packages.py
python3 scripts/build_packages.py
python3 -m unittest discover -s tests -p 'test_*.py'
cd dist && sha256sum --check SHA256SUMS.txt
```

## Pull Requests

请说明变更目标、受影响的产品、验证命令和结果。不得提交凭据、私人文件路径、真实客户材料、未经授权的个人信息或构建目录`dist/`。

提示词产品的静态场景检查应称为“契约测试”；只有实际执行模型或脚本时，才能声称通过了相应行为测试。

