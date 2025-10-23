import createGuid from "../helpers/CreateGUID.js";
import { ErrorCode } from "../utils/ReturnCodes.js";
import BaseComponent from "./BaseComponent.js";

/**
 * コンポーネント配列のインターフェース
 * キー（文字列）でコンポーネントを管理します
 */
interface ComponentsArray {
    [key: string]: BaseComponent;
}

/**
 * プログラムクラス
 * LED表示装置に表示するプログラムを構築します。
 * テキスト、画像、ビデオなどの複数のコンポーネントを含むことができます。
 */
class Program {
	/** プログラムに含まれるコンポーネントの配列 */
	components: ComponentsArray = {};
	/** プログラム作成時のタイムスタンプ（Unix時間） */
	timestamp: number;
	/** プログラムを一意に識別するGUID */
	guid: string;

	/**
	 * 新しいプログラムを作成します
	 * タイムスタンプと一意のGUIDが自動的に生成されます
	 */
	constructor() {
		this.timestamp = Math.round(Date.now() / 1000);
		this.guid = createGuid();
	}

	/**
	 * プログラムをデバイスに送信するためのXML形式に変換します
	 * 新しいプログラムを追加する際に使用されます
	 * @returns デバイスに送信可能な形式のオブジェクト
	 */
	generate = () => {
		const createList = () => Object.keys(this.components).map(componentKey => this.components[componentKey].generate()).flat();
		return {
			"@_timeStamps": this.timestamp,
			"program": {
				"@_guid": this.guid,
				"@_type": "normal",
				// "playControl": {
				// 	"@_count": 1,
				// 	"@_disabled": false,
				// },
				"area": createList()
			}
		};
	};

	/**
	 * 既存のプログラムを更新するためのデータを生成します
	 * generate()との違いは、タイムスタンプを含まないことです
	 * @returns 更新用のオブジェクト
	 */
	generateUpdate = () => {
		const createList = () => Object.keys(this.components).map(componentKey => this.components[componentKey].generate()).flat();
		return {
			"@_guid": this.guid,
			"@_type": "normal",
			"area": createList()
		};
	};

	/**
	 * プログラムにコンポーネントを追加します
	 * @param key - コンポーネントを識別するための一意のキー
	 * @param component - 追加するコンポーネント（BaseComponentを継承したクラス）
	 * @returns 成功した場合はtrue
	 * @throws キーが無効な場合、または既に存在する場合はエラーをスロー
	 */
	addComponent = (key:string, component:BaseComponent): boolean => {
		if(!key)
			throw new Error(ErrorCode.INVALID_COMPONENT_KEY);

		if(this.components[key])
			throw new Error(ErrorCode.COMPONENT_KEY_EXISTS);

		this.components[key] = component;
		return true;
	};
}

export {Program};