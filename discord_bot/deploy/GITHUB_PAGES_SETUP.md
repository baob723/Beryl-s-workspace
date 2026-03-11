# 使用 GitHub Pages 托管隐私政策和服务条款

GitHub Pages 是免费托管静态网页（如隐私政策和服务条款）的绝佳选择。

## 快速设置步骤

### 1. 创建 GitHub 仓库（如果还没有）

如果你已经有了 `Beryl-s-workspace` 仓库，可以直接使用它。

### 2. 创建 GitHub Pages 站点

#### 方法一：使用单独的 `legal` 文件夹（推荐）

1. 在本地项目创建目录：
```bash
mkdir -p docs/legal
cp deploy/legal/*.html docs/legal/
```

2. 创建 `docs/index.html`（主页）：
```html
<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="refresh" content="0; url=legal/privacy-policy.html">
</head>
<body>
    <p>Redirecting to <a href="legal/privacy-policy.html">Privacy Policy</a>...</p>
</body>
</html>
```

3. 推送到 GitHub：
```bash
git add docs/
git commit -m "Add legal pages for GitHub Pages"
git push
```

4. 启用 GitHub Pages：
   - 访问仓库 Settings → Pages
   - Source: Deploy from a branch
   - Branch: main / docs folder
   - 点击 Save

5. 等待几分钟，访问：
   - `https://beryl007.github.io/Beryl-s-workspace/legal/privacy-policy.html`
   - `https://beryl007.github.io/Beryl-s-workspace/legal/terms-of-service.html`

#### 方法二：使用单独的 `github.io` 仓库

1. 创建新仓库：`beryl007.github.io`
2. 上传 HTML 文件到该仓库
3. 访问：`https://beryl007.github.io/privacy-policy.html`

### 3. 更新 Discord Developer Portal

在 Discord Developer Portal → App Directory 中填入：

- **Website URL**: `https://beryl007.github.io/Beryl-s-workspace/`
- **Privacy Policy URL**: `https://beryl007.github.io/Beryl-s-workspace/legal/privacy-policy.html`
- **Terms of Service URL**: `https://beryl007.github.io/Beryl-s-workspace/legal/terms-of-service.html`

---

## 自定义域名（可选）

如果你有自己的域名，可以配置自定义域名：

1. 在 DNS 提供商添加 CNAME 记录：
   - Name: `legal` 或 `bot`
   - Value: `beryl007.github.io`

2. 在 GitHub Pages 设置中添加自定义域名

3. 使用你自己的域名：
   - `https://legal.yourdomain.com/privacy-policy.html`

---

## 注意事项

1. GitHub Pages 站点是公开的，任何人都可以访问
2. 更新 HTML 文件后，可能需要几分钟才能生效
3. 建议使用 HTTPS（GitHub Pages 自动提供）

## 下一步

完成这些设置后，你就可以在 Discord App Directory 申请中使用这些链接了！
