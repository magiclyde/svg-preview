# SVG Preview (Sublime Text 插件)

在 Sublime Text 里预览 SVG：把当前 SVG 转成 PNG 后在弹窗中显示，支持**打开自动预览、编辑实时刷新、保存刷新**。

参照 [chunqiuyiyu/sublime-svg-preview](https://github.com/chunqiuyiyu/sublime-svg-preview) 开发，并修复了它的问题：

- 缓存按内容 hash 判失效（原项目缓存是死代码，每次都重跑转换器）
- `subprocess` 参数列表代替 `os.popen` 字符串拼接（原项目文件名带空格/引号会挂）
- `Path.as_uri()` 正确生成 file:// URL
- 未保存 buffer 也能预览（原项目 `file_name()` 为 None 时崩溃）
- 自动刷新 + 防抖（原项目只能手动右键）
- 默认转换器换成轻量的 rsvg-convert（原项目强制依赖 Inkscape）

## 依赖

```bash
sudo apt install librsvg2-bin   # rsvg-convert
```

也可在设置里切换 inkscape / magick（ImageMagick）。

## 安装

仓库已在本地软链到 Sublime 的 Packages 目录：

```bash
ln -s /path/to/svg-preview ~/.config/sublime-text/Packages/svg-preview
```

若菜单/快捷键没生效，重启 Sublime Text 即可。

## 使用

| 操作 | 快捷键 | 说明 |
|---|---|---|
| 打开 .svg | — | 自动弹出预览（可用 `auto_preview` 关闭） |
| 编辑 | — | 预览已打开时实时刷新（0.8s 防抖） |
| 手动预览 | `Ctrl+Shift+V` | 右键菜单 / 侧边栏也有 `SVG Preview` |
| 开关自动预览 | `Ctrl+Alt+V` | 状态栏显示 `SVG 自动预览` |

## 设置

`Preferences → Package Settings → SVG Preview`（文件：`svg_preview.sublime-settings`）

| 键 | 默认 | 说明 |
|---|---|---|
| `converter` | `"rsvg-convert"` | 转换器，可填 inkscape / magick 或完整路径 |
| `zoom` | `1.0` | PNG 分辨率倍数 |
| `auto_preview` | `true` | 打开 .svg 时自动预览 |
| `refresh_on_save` | `true` | 保存后刷新 |
| `refresh_on_modified` | `true` | 编辑时实时刷新 |
| `modified_debounce` | `0.8` | 编辑防抖（秒） |
| `popup_background` | `""` | 弹窗背景色，如 `"#ffffff"` |

## 开发

- 转换逻辑在 `core.py`（不依赖 `sublime`，可独立测试）；UI 集成在 `svg_preview.py`
- 端到端测试（真实调用 rsvg-convert）：`python3 -I tests/test_core.py`

## 许可

MIT
