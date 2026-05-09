# ANSI2UTF8 Keil

一个用于 Keil 工程的小型命令行工具：递归扫描目录下的 `.c`、`.h` 文件，把 GB2312/GBK/GB18030 编码的源码转换为 UTF-8。已经是 UTF-8 或纯 ASCII 的文件会保持不动。

## 特性

- 默认扫描当前目录下所有 `.c`、`.h` 文件。
- 先用 UTF-8 严格解码，失败后才尝试 `gb2312,gbk,gb18030`。
- 默认写出 UTF-8 无 BOM，可用 `--write-bom` 写 UTF-8 BOM。
- 支持 `--dry-run` 预览、`--backup` 转换前备份、`--check` 用于 CI 检查。
- 只使用 Python 标准库，没有第三方依赖。

## 快速使用

把这个工具目录放到 Keil 工程旁边，或直接复制到工程目录里。Windows 下可以用便捷启动器：

```powershell
.\ansi2utf8.cmd --dry-run D:\path\to\KeilProject
.\ansi2utf8.cmd --backup D:\path\to\KeilProject
```

如果当前目录就是 Keil 工程根目录：

```powershell
python path\to\convert.py --dry-run .
python path\to\convert.py --backup .
```

也可以安装成命令：

```powershell
python -m pip install .
ansi2utf8 --dry-run D:\path\to\KeilProject
ansi2utf8 --backup D:\path\to\KeilProject
```

## 常用命令

预览将会转换哪些文件：

```powershell
ansi2utf8 --dry-run .
```

转换并为每个被改写的文件生成 `.bak`：

```powershell
ansi2utf8 --backup .
```

CI 或提交前检查是否还有 legacy 编码文件，发现需要转换的文件时退出码为 1：

```powershell
ansi2utf8 --check .
```

扫描更多扩展名：

```powershell
ansi2utf8 --ext .c,.h,.cpp,.hpp .
```

只按严格 GB2312 尝试转换：

```powershell
ansi2utf8 --encoding gb2312 .
```

## 默认行为

工具默认跳过 `.git`、`.hg`、`.svn`、`__pycache__` 以及以 `.` 开头的隐藏目录。文件中包含 NUL 字节时会视为二进制并跳过。

转换逻辑是：

1. 文件为空：跳过。
2. 可以用 UTF-8/UTF-8 BOM 解码：跳过。
3. UTF-8 解码失败：依次尝试 `gb2312`、`gbk`、`gb18030`。
4. 成功解码后写为 UTF-8；失败则报告 `[failed]`，退出码为 2。

## 发布到 GitHub

初始化提交：

```powershell
git add .
git commit -m "Initial release"
git branch -M main
```

创建 GitHub 仓库后添加远端并推送：

```powershell
git remote add origin https://github.com/<your-name>/ansi2utf8-keil.git
git push -u origin main
```

## 开发测试

```powershell
python -m unittest discover -s tests
```

当前终端如果还没刷新 PATH，也可以直接用 Python 完整路径运行：

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" -m unittest discover -s tests
```

## License

MIT
