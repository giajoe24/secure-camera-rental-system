const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/cad3be7e-cb5e-4d7c-972a-b07f8d5052f2_42c6d5f1-0513-4c7c-85dd-df5b6af06bf9/pptx/scripts/apply_theme.js");

const THEME = {
  name: "Key Lock",
  headFontFace: "Meiryo UI",
  bodyFontFace: "Meiryo UI",
  colors: {
    dk1: "1E2A33", lt1: "FFFFFF", dk2: "1F3A4D", lt2: "EEF2F5",
    accent1: "C8892B", accent2: "2E7D6B", accent3: "B23A48", accent4: "6B7C8A",
    accent5: "F6EBD9", accent6: "DCE6EC", hlink: "1F3A4D", folHlink: "6B7C8A",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.title = "セキュアカメラ貸出システム 最終報告";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
// C.accent1 brass, accent2 green, accent3 red, accent4 gray, accent5 light brass, accent6 light slate

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.6, w: 8.8, h: 1.2, fontSize: 36, bold: true, color: C.background1, valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.95, w: 8.8, h: 1.2, fontSize: 16, color: C.accent5, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.2, y: 5.25, w: 0.5, h: 0.25, fontSize: 10, color: C.accent4 },
});

let n = 0;
function circle(slide, x, y, d, label, fill) {
  n++;
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill || C.accent1 }, line: { color: fill || C.accent1 }, objectName: "num" + n });
  slide.addText(label, { x, y, w: d, h: d, align: "center", valign: "middle", fontSize: d > 0.6 ? 20 : 14, bold: true, color: C.background1, margin: 0, isTextBox: true });
}
function card(slide, x, y, w, h, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background1 }, line: { color: C.accent6, width: 1 },
    shadow: { type: "outer", color: "1E2A33", opacity: 0.12, blur: 6, offset: 2, angle: 90 },
  });
}
function txt(slide, text, o) { slide.addText(text, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 14, valign: "top" }, o)); }
const SKILL = "/root/.claude/skills/synced/cad3be7e-cb5e-4d7c-972a-b07f8d5052f2_42c6d5f1-0513-4c7c-85dd-df5b6af06bf9/pptx";
// 「ここに入力してください」の枠(黄色)
function todo(slide, x, y, w, h, hint) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: "FFF4C2" }, line: { color: C.accent1, width: 1.5, dashType: "dash" }, objectName: "todo" + (++n) });
  txt(slide, [
    { text: "【ここに入力してください】", options: { bold: true, color: "8A5A00", fontSize: 14, breakLine: true } },
    { text: hint, options: { color: C.accent4, fontSize: 12 } },
  ], { x: x + 0.2, y: y + 0.15, w: w - 0.4, h: h - 0.3 });
}
function shot(slide, file, x, y, w) {
  slide.addShape(pres.shapes.RECTANGLE, { x: x - 0.03, y: y - 0.03, w: w + 0.06, h: w * 0.6 + 0.06, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: "frame" + (++n) });
  slide.addImage({ path: file, x, y, w, h: w * 0.6, altText: "画面" });
}

// 1. 表紙
pres.addSection({ title: "はじめに" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "はじめに" });
s.addText("セキュアカメラ貸出システム", { placeholder: "title" });
s.addText("最終報告 ― 作ったもの・苦労したこと・学んだこと\n2026年12月9日　【氏名を入力してください】", { placeholder: "body" });
s.addNotes("（約20秒）これから、職場実践実習で取り組んだセキュアカメラ貸出システムについて報告します。");

// 2. 依頼の背景
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "はじめに" });
s.addText("依頼の背景", { placeholder: "title" });
const bg = [
  ["今まで", "台帳に手で書き、\n管理者の承認をもらって借りる", C.accent4],
  ["困りごと", "管理者は在宅勤務や\n出張でいないことが多い", C.accent3],
  ["やりたいこと", "管理者がいなくても、\nスムーズに・安全に借りたい", C.accent2],
];
bg.forEach((b, i) => {
  const x = 0.5 + i * 3.1;
  card(s, x, 1.35, 2.75, 2.3);
  s.addShape(pres.shapes.RECTANGLE, { x, y: 1.35, w: 2.75, h: 0.55, fill: { color: b[2] }, line: { color: b[2] }, objectName: "bghead" + i });
  txt(s, b[0], { x, y: 1.35, w: 2.75, h: 0.55, align: "center", valign: "middle", fontSize: 17, bold: true, color: C.background1 });
  txt(s, b[1], { x: x + 0.2, y: 2.1, w: 2.35, h: 1.4, fontSize: 15, color: C.text1, valign: "middle", align: "center" });
  if (i < 2) s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + 2.83, y: 2.35, w: 0.2, h: 0.3, rotate: 90, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "bgarrow" + i });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 3.95, w: 9.0, h: 0.75, rectRadius: 0.08, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: "bgmsg" });
txt(s, [
  { text: "台帳の代わりに、記録を自動で残すシステムを作る", options: { bold: true, fontSize: 17, color: C.text2 } },
], { x: 0.75, y: 3.95, w: 8.6, h: 0.75, valign: "middle" });
s.addNotes("（約50秒）今は台帳に書いて管理者の承認をもらって借りています。ところが管理者は在宅勤務や出張で不在のことが多く、借りたいときに借りられません。そこで、管理者がいなくても登録された人なら借りられて、誰がいつ借りたかが自動で残る仕組みを作ることになりました。");

// 3. 依頼の内容と作ったもの
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "はじめに" });
s.addText("依頼の内容と、作ったもの", { placeholder: "title" });
const req = [
  "登録された社員だけが使える",
  "台帳の代わりに記録を残す",
  "マニュアルがなくても使える",
  "借りる人の情報を画面に出す",
  "貸出時間は 15分〜8時間から選ぶ",
  "鍵は出し入れのときだけ使う",
];
txt(s, "主なご依頼", { x: 0.5, y: 1.2, w: 4.2, h: 0.35, fontSize: 15, bold: true, color: C.accent1 });
txt(s, req.map((r, i) => ({ text: r, options: { bullet: true, breakLine: i < req.length - 1, paraSpaceAfter: 6 } })),
  { x: 0.5, y: 1.6, w: 4.3, h: 2.4, fontSize: 14 });
txt(s, "社員証 → 時間 → 確認 → ロックが外れて鍵を出す", { x: 0.5, y: 4.15, w: 4.3, h: 0.6, fontSize: 13, color: C.accent4 });
shot(s, "1_home.png", 5.1, 1.2, 4.4);
txt(s, "ラズパイ ＋ 7インチのタッチ画面 ＋ カードリーダー ＋ 電気で外れるロック", { x: 5.1, y: 3.95, w: 4.4, h: 0.6, fontSize: 12, color: C.accent4, align: "center" });
s.addNotes("（約50秒）ご依頼の主な内容はこの6つです。作ったのは、ラズパイとタッチ画面、カードリーダー、電気で外れるロックを組み合わせたシステムです。カメラは鍵の掛かった棚にあり、その鍵をこのロックで管理します。社員証をかざして時間を選び、確認するとロックが外れて鍵を取り出せます。詳しくは2日目に実機で触っていただけます。");

// 4. 結果
pres.addSection({ title: "結果" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "結果" });
s.addText("結果：必須の23項目をすべて実現", { placeholder: "title" });
[["23 / 23", "必須の機能（MUST）"], ["23", "追加の機能（WANT）"], ["13", "中間報告でいただいた\nご指摘への対応"]].forEach((st, i) => {
  const x = 0.5 + i * 3.1;
  card(s, x, 1.3, 2.75, 1.9);
  txt(s, st[0], { x, y: 1.4, w: 2.75, h: 0.95, fontSize: 40, bold: true, color: C.accent1, align: "center", valign: "middle" });
  txt(s, st[1], { x, y: 2.35, w: 2.75, h: 0.75, fontSize: 14, color: C.text1, align: "center" });
});
txt(s, [
  { text: "追加の例：", options: { bold: true, color: C.text2 } },
  { text: "延長／期限切れの表示とブザー／利用登録の申請／管理者の暗証番号／履歴の絞り込みと Excel 保存／PC に記録を渡す／こじ開けの検知", options: {} },
], { x: 0.5, y: 3.5, w: 9.0, h: 0.9, fontSize: 13 });
s.addNotes("（約40秒）お客様と決めた必須の23項目はすべて実現しました。そのうえで追加の機能を23個作り、中間報告でいただいた13個のご指摘にも対応しました。");

// 5. 工夫したこと
pres.addSection({ title: "工夫と苦労" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "工夫と苦労" });
s.addText("工夫したこと", { placeholder: "title" });
const kufu = [
  ["記録を確実に", "ロックが閉まったのを確かめてから「完了」。記録は足すだけで、書き換え・削除をしない"],
  ["迷わない画面", "大きいボタン・短い言葉・今どの手順かを表示。色だけでなく文字でも状態を出す"],
  ["安全側に倒す", "記録できなければ開けない。停電ではロックは閉まったまま。配線はテープで絶縁"],
  ["守る", "管理者は社員証＋暗証番号。番号はハッシュ化して保存し、3回まちがえると5分ロック"],
];
kufu.forEach((k, i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.75;
  card(s, x, y, 4.35, 1.55);
  circle(s, x + 0.2, y + 0.2, 0.5, String(i + 1));
  txt(s, k[0], { x: x + 0.85, y: y + 0.22, w: 3.3, h: 0.45, fontSize: 17, bold: true, color: C.text2, valign: "middle" });
  txt(s, k[1], { x: x + 0.85, y: y + 0.72, w: 3.35, h: 0.75, fontSize: 12, color: C.text1 });
});
s.addNotes("（約60秒）工夫したことは4つです。1つ目は記録の確実さで、ロックが開いてまた閉まったのをスイッチで確かめてから完了にしています。2つ目は、マニュアルなしで使える画面です。3つ目は安全で、記録に失敗したらロックを開けないなど、問題が起きたら安全な方に倒すようにしました。4つ目はセキュリティで、管理画面には社員証と暗証番号の両方が必要です。");

// 6. 苦労したこと
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "工夫と苦労" });
s.addText("苦労したこと", { placeholder: "title" });
const kuro = [
  ["画面を止めずに待つ", "社員証の読み取りを待つ間も画面を動かす必要があった。読み取りを別の処理（スレッド）に分けて解決。ブザーが鳴ったり鳴らなかったりする原因も、同じ「待つ処理」だった"],
  ["お客様の言葉に合わせる", "「扉」「入口」など自分の言葉がお客様に伝わらなかった。「ロック」「ホーム画面」など、使う人の言葉に直した"],
  ["実機でしか分からない問題", "ブザーの音が小さい、指でのスクロールが動かない、など PC では気づけなかった。実機で試して直すことを繰り返した"],
];
kuro.forEach((k, i) => {
  const y = 1.2 + i * 1.0;
  circle(s, 0.5, y + 0.1, 0.5, String(i + 1), C.accent2);
  txt(s, k[0], { x: 1.15, y, w: 3.0, h: 0.7, fontSize: 15, bold: true, color: C.text2, valign: "middle" });
  txt(s, k[1], { x: 4.0, y, w: 5.5, h: 0.9, fontSize: 11.5, color: C.text1, valign: "middle" });
});
todo(s, 0.5, 4.25, 9.0, 0.8, "自分が一番苦労したこと・そのとき感じたこと（例：最初は○○が分からず、△△して乗り越えた）");
s.addNotes("（約70秒）苦労したことです。1つ目は、社員証を待っている間に画面が固まってしまう問題で、読み取りを別の処理に分けて解決しました。【ここに自分の言葉で補足】");

// 7. 学んだこと
pres.addSection({ title: "学んだこと" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "学んだこと" });
s.addText("実習を通して学んだこと", { placeholder: "title" });
todo(s, 0.5, 1.25, 9.0, 1.15, "1つ目（ヒント：使う人の立場で考える ― お客様のご指摘で、自分では気づかない使いにくさがあると分かった）");
todo(s, 0.5, 2.55, 9.0, 1.15, "2つ目（ヒント：要件を先に決める ― 仕様書を「何をするか → どう作るか」の順に直したこと）");
todo(s, 0.5, 3.85, 9.0, 1.15, "3つ目（ヒント：報告・相談 ― 文言などは先に確認してから変える、こまめに見せて意見をもらう）");
s.addNotes("（約70秒）【ここに入力してください】");

// 8. 今後に向けて
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "学んだこと" });
s.addText("今後（次の職場実践実習）に向けて", { placeholder: "title" });
todo(s, 0.5, 1.25, 9.0, 1.7, "次の実習で生かしたいこと（ヒント：最初にお客様と要件と言葉をそろえる／早めに実機で試す など）");
todo(s, 0.5, 3.1, 9.0, 1.7, "これから身につけたいこと（ヒント：設計書の書き方、テストの仕方、電子回路 など）");
s.addNotes("（約50秒）【ここに入力してください】");

// 9. まとめ
s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "学んだこと" });
s.addText("ありがとうございました", { placeholder: "title" });
s.addText("2日目は実機を置いています。ぜひ社員証をかざして、借りる・返すを試してください。", { placeholder: "body" });
s.addNotes("（約10秒）ご清聴ありがとうございました。2日目は実機を置いていますので、ぜひ触ってみてください。");

(async () => {
  await pres.writeFile({ fileName: "最終報告.pptx" });
  await applyTheme("最終報告.pptx", THEME);
})();
