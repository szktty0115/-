import Anthropic from "@anthropic-ai/sdk";
import { TwitterApi } from "twitter-api-v2";
import { readFileSync } from "node:fs";

const MODEL = "claude-opus-4-7";
const GENRES_PATH = "config/genres.json";
const TWEET_LIMIT = 140;

function required(name: string): string {
  const v = process.env[name];
  if (!v) throw new Error(`Missing env var: ${name}`);
  return v;
}

function pickGenre(): string {
  const override = process.env.GENRE?.trim();
  if (override) return override;
  const genres: string[] = JSON.parse(readFileSync(GENRES_PATH, "utf8"));
  if (genres.length === 0) throw new Error(`${GENRES_PATH} is empty`);
  return genres[Math.floor(Math.random() * genres.length)];
}

function extractText(blocks: Anthropic.ContentBlock[]): string {
  return blocks
    .filter((b): b is Anthropic.TextBlock => b.type === "text")
    .map((b) => b.text)
    .join("\n")
    .trim();
}

async function generateArticle(
  anthropic: Anthropic,
  genre: string,
): Promise<string> {
  const response = await anthropic.messages.create({
    model: MODEL,
    max_tokens: 16000,
    thinking: { type: "adaptive" },
    system:
      "あなたは日本語で執筆するプロのライターです。読者を引き込む、具体例と示唆に富んだ記事を書きます。",
    messages: [
      {
        role: "user",
        content: `次のジャンルで500〜800字程度の記事を1本書いてください。

ジャンル: ${genre}

要件:
- 日本語
- タイトル + 本文の形式（タイトルは1行目、その後本文）
- 前置きや「了解しました」のような返事は不要、記事本文だけを返す`,
      },
    ],
  });
  return extractText(response.content);
}

async function summarizeToTweet(
  anthropic: Anthropic,
  article: string,
): Promise<string> {
  const response = await anthropic.messages.create({
    model: MODEL,
    max_tokens: 4000,
    thinking: { type: "adaptive" },
    messages: [
      {
        role: "user",
        content: `次の記事を、X (旧Twitter) に投稿する1ツイートに要約してください。

制約:
- 日本語で${TWEET_LIMIT}文字以内（厳守）
- ハッシュタグは付けない
- URL や絵文字は使わない
- 興味を引く一文で、記事の核心が伝わるように
- 前置きや説明は不要、ツイート本文だけを返す

---
${article}`,
      },
    ],
  });
  const text = extractText(response.content);
  if ([...text].length > TWEET_LIMIT) {
    throw new Error(
      `Tweet exceeds ${TWEET_LIMIT} chars (${[...text].length}): ${text}`,
    );
  }
  return text;
}

async function postToX(text: string): Promise<string> {
  const client = new TwitterApi({
    appKey: required("TWITTER_API_KEY"),
    appSecret: required("TWITTER_API_SECRET"),
    accessToken: required("TWITTER_ACCESS_TOKEN"),
    accessSecret: required("TWITTER_ACCESS_TOKEN_SECRET"),
  });
  const { data } = await client.v2.tweet(text);
  return data.id;
}

async function main(): Promise<void> {
  const genre = pickGenre();
  console.log(`Genre: ${genre}`);

  const anthropic = new Anthropic();

  const article = await generateArticle(anthropic, genre);
  console.log("--- Article ---");
  console.log(article);

  const tweet = await summarizeToTweet(anthropic, article);
  console.log("--- Tweet ---");
  console.log(tweet);
  console.log(`(length: ${[...tweet].length})`);

  if (process.env.DRY_RUN === "1") {
    console.log("DRY_RUN=1 — skipping post.");
    return;
  }

  const id = await postToX(tweet);
  console.log(`Posted: https://x.com/i/web/status/${id}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
