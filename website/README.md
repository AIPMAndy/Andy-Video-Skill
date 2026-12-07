# Andy Video Skill 官网源码

这个目录生成项目的独立静态站。页面内容和导航可直接从 HTML 读取。浏览器端脚本负责 Skill 筛选、复制及本地简报生成。案例图片来自仓库现有的公开展示资源。

## 构建与验收

从仓库根目录运行：

~~~sh
python3 website/build.py
python3 website/verify.py
node --check website/assets/site.js
~~~

构建生成 website/dist。要更换宿主时，将实际 HTTPS 站点根地址作为 build.py 的 --origin 参数传入，让 canonical、sitemap、robots 和 llms.txt 同步更新。发布时上传 dist 的完整内容，确保 /cases/ 等目录入口与 robots.txt、sitemap.xml、llms.txt 保持正确 MIME 和内容。

~~~sh
python3 website/verify.py --public
~~~

该命令从构建结果读取站点地址，用匿名 GET 复查可索引页面、索引文件及核心静态资源的 HTTP、内容和响应字节。ChatGPT Sites 若在 HTML 末尾追加平台脚本，校验器单独报出新增字节，逐字节比较其余 HTML。另用桌面与手机视口检查导航、微信和提示词复制、下载、搜索筛选及简报。

## 维护内容

案例、提示词和 Skill 索引在 catalog.py。案例出处使用公开源仓的固定版本。更新引用时同步复核作品、源码、流程和许可。公司服务与业务联系以 Andy 官方站点公示为准。公开联系方式可在 /contact/ 和各页页脚查看。

站点代码与原创模板遵循仓库的 MIT 许可。已引用作品和外部工具的使用条件见各案例的来源。
