$md = '# 优化版测试' + "`n" + 
      '这是通过 **FastAPI** 和 **Marked.js** 渲染的预览。' + "`n`n" + 
      '```python' + "`n" + 
      "print('Hello Optimized World')" + "`n" + 
      '```'

$body = @{ markdown = $md } | ConvertTo-Json -Compress
$headers = @{ "X-Token" = "antigravity_secret" }
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/view" -ContentType "application/json" -Body $body -Headers $headers
Write-Host "✅ 已发送优化版测试指令" -ForegroundColor Green
