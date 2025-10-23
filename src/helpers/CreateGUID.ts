import crypto from "crypto";

/**
 * ランダムなGUID（グローバル一意識別子）を生成します
 * プログラムやコンポーネントを一意に識別するために使用されます
 *
 * @returns 12文字の16進数文字列（6バイトのランダムデータから生成）
 */
const createGuid = () => crypto.randomBytes(6).toString("hex");

export default createGuid;