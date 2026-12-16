// Build-time generated /llms-full.txt: every page under src/pages with the
// title + description it passes to the Base layout. New pages/guides are
// picked up automatically on the next build; keep title/description props
// on <Base> so they show up here with a real summary.
import type { APIRoute } from 'astro';

const SITE = 'https://jiewuai.com';
const DEFAULT_DESC =
  '免费在线图片工具：引流图生成器、图片加噪点、二维码美化、小红书封面生成等，纯前端本地处理，免注册。';

const modules = import.meta.glob('./**/*.astro', {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>;

function prop(src: string, name: string): string | undefined {
  const m = src.match(new RegExp(`${name}\\s*=\\s*"([^"]*)"`));
  return m?.[1]?.trim() || undefined;
}

function urlFor(path: string): string {
  // ./index.astro -> / ; ./tools/index.astro -> /tools/ ;
  // ./guides/wechat-image-guide.astro -> /guides/wechat-image-guide/
  const slug = path.replace(/^\.\//, '').replace(/\.astro$/, '').replace(/(^|\/)index$/, '');
  return slug ? `${SITE}/${slug}/` : `${SITE}/`;
}

function section(url: string): string {
  const path = url.slice(SITE.length);
  if (path === '/') return '首页';
  if (path.startsWith('/tools/')) return '工具';
  if (path.startsWith('/guides/')) return '教程';
  if (path.startsWith('/resources/')) return '资源库';
  return '其他';
}

export const GET: APIRoute = () => {
  const order = ['首页', '工具', '教程', '资源库', '其他'];
  const groups = new Map<string, string[]>(order.map((k) => [k, []]));
  const entries = Object.entries(modules)
    .map(([path, src]) => ({
      url: urlFor(path),
      title: prop(src, 'title') ?? path,
      desc: prop(src, 'description') ?? DEFAULT_DESC,
    }))
    .sort((a, b) => a.url.localeCompare(b.url));
  for (const e of entries) {
    groups.get(section(e.url))!.push(`- [${e.title}](${e.url}): ${e.desc}`);
  }
  const lines = [
    '# Jiewuai（解悟 AI）— 完整索引',
    '',
    '> 免费在线图片工具与资源库：引流图生成器、图片加噪点、二维码美化、小红书封面生成器，另有工具教程与资源库。图片处理均在浏览器本地完成，不上传服务器，免注册。以下为全站每一页的标题与摘要；简版索引见 https://jiewuai.com/llms.txt',
    '',
  ];
  for (const k of order) {
    const items = groups.get(k)!;
    if (items.length) lines.push(`## ${k}`, '', ...items, '');
  }
  return new Response(lines.join('\n').trimEnd() + '\n', {
    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
  });
};
