// The words about me and the picture: index.html has them as content.example.json does (for
// readers without scripts and for search engines; tools/content.test.mjs holds the two
// together), and what Lucent wrote instead goes in here.
import { escHtml } from './utils.js?v=7bd5cc8e6f';

export const aboutHtml = (about) => ({
  aboutLede: escHtml(about.lede),
  aboutLine: escHtml(about.line),
  aboutBody: about.body.map((p) => `<p>${escHtml(p)}</p>`).join(''),
  aboutInterests: about.interests.map((i) => `<li><b>${escHtml(i.title)}</b> ${escHtml(i.text)}</li>`).join(''),
});

export function initAbout(about) {
  for (const [id, html] of Object.entries(aboutHtml(about))) document.getElementById(id).innerHTML = html;
  const picture = document.getElementById('aboutPicture');
  if (picture.getAttribute('src') !== about.picture) picture.src = about.picture;
}
