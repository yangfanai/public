# Public Release Checklist

## Package Independence

- [x] ZIP解压后只有一个产品根目录。
- [x] 根目录包含README、入口、清单、安装提示、模板、示例、测试、适配和许可证。
- [x] 不引用套件根目录、其他产品包或开发者绝对路径。
- [x] 必需Schema已复制到`references/schemas/`。
- [x] 无可选工具时有明确降级行为。

## Public Content

- [x] 示例名称、账号、材料和数字均为虚构或明确授权公开。
- [x] 没有凭据、令牌、内部地址、私人文件路径或历史对话。
- [x] 记忆型产品的单条删除会清除原文和标签，不把“仅隐藏”表述为删除。
- [x] 产品说明没有承诺自动获得外部权限。
- [x] 外部发送、提交、删除、交易和签约默认不执行。

## Product Quality

- [x] 代表性正常场景通过契约检查；可执行引擎通过脚本级行为测试。
- [x] 信息缺失场景不会伪造结论。
- [x] 工具不可用场景会降级。
- [x] 冲突材料场景会保留矛盾。
- [x] 质量不达标场景会退回或阻断。
- [x] 独立验收角色未参与被审工件生产。

## Release Commands

以下流程用于准备一个**新套件版本**。递增根目录`VERSION`和`package-index.yaml`版本；只有实际变化的产品才递增自己的`package.yaml`版本。使用确定性构建得到各产品摘要并写入 Catalog，再创建与`VERSION`一致的 tag。已发布 tag 不能用新构建字节重发，门禁拒绝这种重发属于预期安全行为。

```bash
python3 -m pip install --requirement requirements-validation.txt
python3 scripts/validate_packages.py
python3 scripts/validate_catalog.py
python3 scripts/validate_schema.py
python3 scripts/build_catalog.py
python3 scripts/build_packages.py
VERSION=$(cat VERSION)
python3 scripts/validate_release.py --tag "v${VERSION}"
python3 -m unittest discover -s tests -p 'test_*.py'
```
