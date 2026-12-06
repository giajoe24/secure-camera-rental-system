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

// 自分の体験で書きかえる欄(黄色)。「こういうことを書く」という例を入れておく
function example(slide, x, y, w, h, head, body) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: "FFF4C2" }, line: { color: C.accent1, width: 1.5, dashType: "dash" }, objectName: "ex" + (++n) });
  txt(slide, [
    { text: head, options: { bold: true, color: C.text2, fontSize: 15, breakLine: true } },
    { text: body, options: { color: C.text1, fontSize: 11.5 } },
  ], { x: x + 0.2, y: y + 0.1, w: w - 0.4, h: h - 0.2 });
}
function exampleNote(slide) {
  txt(slide, "黄色の枠は例です。自分の体験・言葉に書きかえてください", { x: 5.0, y: 5.22, w: 4.1, h: 0.25, fontSize: 9, color: "8A5A00", align: "right" });
}
// 右上に、アジェンダのどこの話かを出す
const AGENDA = ["依頼の背景と内容", "作ったものと結果", "工夫した点・苦労した点", "実習を通して学んだこと", "今後に向けて"];
function tag(slide, i) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.9, y: 0.08, w: 2.6, h: 0.3, rectRadius: 0.06, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "tag" + (++n) });
  txt(slide, `${i}. ${AGENDA[i - 1]}`, { x: 6.9, y: 0.08, w: 2.6, h: 0.3, fontSize: 10, color: C.accent4, align: "center", valign: "middle" });
}

// 1. 表紙
pres.addSection({ title: "はじめに" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "はじめに" });
s.addText("セキュアカメラ貸出管理システムの開発結果", { placeholder: "title", fontSize: 30 });
s.addText("職場実践実習　最終報告会\n2026年12月9日　【氏名】", { placeholder: "body" });
s.addNotes("（約15秒）\n" +
  "【氏名】です。職場実践実習で取り組んだ、セキュアカメラ貸出管理システムの開発結果について報告します。");

// 2. アジェンダ
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "はじめに" });
s.addText("アジェンダ", { placeholder: "title" });
AGENDA.forEach((a, i) => {
  const y = 1.25 + i * 0.72;
  circle(s, 0.9, y, 0.5, String(i + 1), i === 2 || i === 3 ? C.accent2 : C.accent1);
  txt(s, a, { x: 1.6, y, w: 6.0, h: 0.5, fontSize: 20, bold: i === 2 || i === 3, color: C.text2, valign: "middle" });
});
txt(s, "特に 3・4 を中心にお話しします", { x: 5.6, y: 4.9, w: 3.9, h: 0.3, fontSize: 12, color: C.accent2, align: "right" });
s.addNotes("（約15秒）\n" +
  "この順番でお話しします。特に、3の工夫と苦労、4の学んだことを中心にお話しします。");

// 3. 依頼の背景
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "はじめに" });
s.addText("依頼の背景", { placeholder: "title" });
tag(s, 1);
const bg = [
  ["今まで", "台帳に手で書き、\n管理者の承認をもらって借りる", C.accent4],
  ["困りごと", "管理者は在宅勤務や\n出張でいないことが多い", C.accent3],
  ["やりたいこと", "管理者がいなくても、\nすぐ・安全に借りたい", C.accent2],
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
txt(s, "管理者がいなくても借りられて、記録が自動で残るシステムを作る",
  { x: 0.75, y: 3.95, w: 8.6, h: 0.75, valign: "middle", bold: true, fontSize: 17, color: C.text2 });
s.addNotes("（約50秒）\n" +
  "まず前提として、社内では機密の関係で、写真撮影が基本的に禁止されています。そのため、撮影に使うこのカメラは厳しく管理されています。\n" +
  "今は、借りるときに台帳に手で書き、管理者の承認をもらっています。\n" +
  "ところが管理者は在宅勤務や出張で不在のことが多く、借りたいときにすぐ借りられません。\n" +
  "そこで、管理者がいなくても借りられて、誰がいつ借りたかが自動で残るシステムを作ることになりました。");

// 4. 依頼の内容
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "はじめに" });
s.addText("依頼の内容", { placeholder: "title" });
tag(s, 1);
const req = [
  ["登録された社員だけが使える", false],
  ["台帳の代わりに記録を残す", false],
  ["マニュアルがなくても使える", true],
  ["借りる人の情報を画面に出す", false],
  ["貸出時間は 15分〜8時間から選ぶ", false],
  ["鍵は出し入れのときだけ使い、\n持ち歩かない", true],
];
req.forEach((r, i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.2 + Math.floor(i / 2) * 1.1;
  card(s, x, y, 4.35, 0.9, r[1] ? C.accent5 : C.background1);
  circle(s, x + 0.2, y + 0.22, 0.46, String(i + 1), r[1] ? C.accent1 : C.accent4);
  txt(s, r[0], { x: x + 0.85, y, w: 3.4, h: 0.9, fontSize: 15, bold: r[1], color: C.text2, valign: "middle" });
});
txt(s, "カメラは鍵の掛かった棚に入っている。その鍵を管理することで、カメラを管理する",
  { x: 0.5, y: 4.55, w: 9.0, h: 0.4, fontSize: 13, color: C.accent4 });
s.addNotes("（約40秒）\n" +
  "ご依頼の主な内容はこの6つです。カメラは鍵の掛かった棚に入っていて、その鍵を管理することでカメラを管理します。\n" +
  "この中で特に大事にしたのが、3番の「マニュアルがなくても使える」と、6番の「鍵は出し入れのときだけ使い、持ち歩かない」です。この2つは、あとの工夫と苦労の話につながります。");

// 5. 作ったものと結果
pres.addSection({ title: "結果" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "結果" });
s.addText("作ったものと結果", { placeholder: "title" });
tag(s, 2);
shot(s, "1_home.png", 0.5, 1.2, 4.6);
txt(s, "ラズパイ ＋ タッチ画面 ＋ カードリーダー ＋ 電気で外れるロック",
  { x: 0.5, y: 4.06, w: 4.6, h: 0.3, fontSize: 11, color: C.accent4, align: "center" });
txt(s, "社員証 → 時間を選ぶ → 確認 → ロックが外れて鍵を出す → 鍵を戻して閉める",
  { x: 0.5, y: 4.4, w: 4.6, h: 0.5, fontSize: 11.5, bold: true, color: C.text2, align: "center" });
[["23 / 23", "必須の機能（MUST）"], ["23", "追加の機能（WANT）"], ["13", "中間報告のご指摘に対応"]].forEach((st, i) => {
  const y = 1.2 + i * 1.2;
  card(s, 5.5, y, 4.0, 1.0);
  txt(s, st[0], { x: 5.6, y, w: 1.8, h: 1.0, fontSize: 30, bold: true, color: C.accent1, align: "center", valign: "middle" });
  txt(s, st[1], { x: 7.4, y, w: 2.0, h: 1.0, fontSize: 13, color: C.text1, valign: "middle" });
});
s.addNotes("（約60秒）\n" +
  "作ったのは、ラズパイに7インチのタッチ画面、社員証を読むカードリーダー、電気で外れるロックをつないだシステムです。\n" +
  "使い方は、社員証をかざして、貸出時間を選び、確認を押すとロックが外れて鍵を取り出せます。鍵を戻してロックを閉めると、記録が完了します。\n" +
  "結果として、お客様と決めた必須の23項目はすべて実現しました。そのうえで、延長や利用登録の申請、履歴の絞り込みなど、追加の機能を23個作りました。中間報告でいただいた13個のご指摘にも対応しました。\n" +
  "実機は2日目に置いていますので、ぜひ触ってみてください。");

// 6. 工夫したこと
pres.addSection({ title: "工夫と苦労" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "工夫と苦労" });
s.addText("工夫したこと", { placeholder: "title" });
tag(s, 3);
const kufu = [
  ["記録を確実に", "ロックが閉まったのを確かめてから「完了」。記録は足すだけで、書き換え・削除をしない"],
  ["迷わない画面", "大きいボタン・短い言葉・今どの手順かを表示。色だけでなく文字でも状態を出す"],
  ["安全側に倒す", "記録できなければ開けない。停電ではロックは閉まったまま。配線はテープで絶縁"],
  ["守る", "管理者は社員証＋暗証番号。番号はそのまま保存せず、3回まちがえると5分ロック"],
];
kufu.forEach((k, i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.75;
  card(s, x, y, 4.35, 1.55);
  circle(s, x + 0.2, y + 0.2, 0.5, String(i + 1));
  txt(s, k[0], { x: x + 0.85, y: y + 0.22, w: 3.3, h: 0.45, fontSize: 17, bold: true, color: C.text2, valign: "middle" });
  txt(s, k[1], { x: x + 0.85, y: y + 0.72, w: 3.35, h: 0.75, fontSize: 12, color: C.text1 });
});
s.addNotes("（約60秒）\n" +
  "工夫したことは4つです。\n" +
  "1つ目は記録の確実さです。ロックが開いて、また閉まったのをスイッチで確かめてから「完了」にしています。記録は足すだけで、あとから書き換えたり消したりしません。\n" +
  "2つ目は、マニュアルなしで使える画面です。ボタンを大きくし、今どの手順にいるかを画面の上に出しています。\n" +
  "3つ目は安全です。記録に失敗したらロックを開けない、停電してもロックは閉まったまま、というように、問題が起きたら安全な方に倒しています。配線はテープで絶縁しています。\n" +
  "4つ目はセキュリティで、管理画面に入るには社員証と暗証番号の両方が必要です。");

// 7. 苦労したこと
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "工夫と苦労" });
s.addText("苦労したこと", { placeholder: "title" });
tag(s, 3);
const kuro = [
  ["画面を止めずに待つ", "社員証を待つ間も画面を動かす必要があった。読み取りを別の処理（スレッド）に分けて解決。ブザーが短くしか鳴らない原因も、同じ「待つ処理」だった"],
  ["お客様の言葉に合わせる", "「扉」「入口」など自分の言葉が伝わらなかった。「ロック」「ホーム画面」など、使う人の言葉に直した"],
  ["実機でしか分からない問題", "ブザーの音が小さい、指でのスクロールが動かない、など PC では気づけなかった。実機で試して直すことを繰り返した"],
];
kuro.forEach((k, i) => {
  const y = 1.15 + i * 0.95;
  circle(s, 0.5, y + 0.1, 0.5, String(i + 1), C.accent2);
  txt(s, k[0], { x: 1.15, y, w: 2.8, h: 0.7, fontSize: 15, bold: true, color: C.text2, valign: "middle" });
  txt(s, k[1], { x: 4.0, y, w: 5.5, h: 0.85, fontSize: 11.5, color: C.text1, valign: "middle" });
});
example(s, 0.5, 4.05, 9.0, 1.1, "一番苦労したこと（例）",
  "ブザーが「ピッ」と短くしか鳴らず、最初は音量の問題だと思っていた。鳴る時間を測ってみて、次の画面を作る処理に邪魔されていると分かった。思い込まずに、1つずつ確かめる大切さを知った。");
exampleNote(s);
s.addNotes("（約70秒）\n" +
  "苦労したことは3つです。\n" +
  "1つ目は、社員証を待っている間に画面が固まってしまう問題です。読み取りを別の処理に分けて解決しました。\n" +
  "2つ目は言葉です。私が使っていた「扉」や「入口」という言葉が、お客様に伝わりませんでした。使う人の言葉に合わせて「ロック」「ホーム画面」に直しました。\n" +
  "3つ目は、実機でしか分からない問題です。ブザーの音が小さい、指でのスクロールが効かないなど、PCでは気づけないことが多くありました。\n" +
  "【ここは自分の言葉で】一番苦労したのは〜です。最初は〜だと思っていましたが、〜して原因が分かりました。");

// 8. 学んだこと
pres.addSection({ title: "学んだこと" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "学んだこと" });
s.addText("実習を通して学んだこと", { placeholder: "title" });
tag(s, 4);
example(s, 0.5, 1.15, 9.0, 1.2, "1. 使う人の立場で考える（例）",
  "「扉」という言葉や、操作の時間制限など、作る側の都合で決めていたことが、使う人には分かりにくかった。中間報告で13個のご指摘をいただき、自分では気づけない使いにくさがあると分かった。");
example(s, 0.5, 2.45, 9.0, 1.2, "2. 基礎知識が足りないと、安全に作れない（例）",
  "記録を PC に渡す機能で、どこまで公開されるか（公開範囲）や、認証・認可を十分に考えていなかった。パスワードの仕組みは自分で作らず、実績のある仕組みを使うべきだと教わった。");
example(s, 0.5, 3.75, 9.0, 1.2, "3. 早めに見せて、確認する（例）",
  "文言などを自分の判断で変えて、あとから直すことがあった。変える前に聞く、こまめに見せて意見をもらうことで、手戻りが減った。");
exampleNote(s);
s.addNotes("（約70秒）\n" +
  "実習を通して学んだことは3つです。\n" +
  "1つ目は、使う人の立場で考えることです。【自分の体験：例）中間報告でご指摘をいただき、自分では使いやすいと思っていた画面にも、分かりにくいところがあると気づきました。】\n" +
  "2つ目は、基礎知識の大切さです。【自分の体験：例）記録をPCに渡す機能で、公開範囲や認証について指摘を受け、知らないことが多いと気づきました。】\n" +
  "3つ目は、早めに見せて確認することです。【自分の体験：例）文言を自分の判断で変えて直すことになり、先に聞くことの大切さを知りました。】");

// 9. 今後に向けて
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "学んだこと" });
s.addText("今後（次の職場実践実習）に向けて", { placeholder: "title" });
tag(s, 5);
example(s, 0.5, 1.2, 9.0, 1.7, "次の実習で生かしたいこと（例）",
  "・最初にお客様と、要件と使う言葉をそろえる\n・作り込む前に、試作品を早めに見せて意見をもらう\n・変える前に確認する（報告・連絡・相談）");
example(s, 0.5, 3.05, 9.0, 1.7, "これから身につけたいこと（例）",
  "・基本情報技術者の勉強（特にネットワークとセキュリティ）\n・作ったものを、自分の言葉で説明できるようにする\n・安全な仕組みは自作せず、実績のあるものを選べるようになる");
exampleNote(s);
s.addNotes("（約40秒）\n" +
  "今後に向けてです。\n" +
  "次の実習では、【例）最初にお客様と要件や言葉をそろえること、早めに試作品を見せることを生かしたい】と考えています。\n" +
  "また、【例）今回、ネットワークやセキュリティの基礎が足りないと感じたので、基本情報技術者の勉強をして、】安全な仕組みを自分で考えられるようになりたいです。");

// 10. 終わり
s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "学んだこと" });
s.addText("ありがとうございました", { placeholder: "title" });
s.addText("2日目は実機を置いています。ぜひ社員証をかざして、借りる・返すを試してください。", { placeholder: "body" });
s.addNotes("（約10秒）\n" +
  "以上で発表を終わります。ご清聴ありがとうございました。");

(async () => {
  await pres.writeFile({ fileName: "最終報告.pptx" });
  await applyTheme("最終報告.pptx", THEME);
})();
