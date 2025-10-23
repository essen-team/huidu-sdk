/* eslint-disable no-async-promise-executor */
/* eslint-disable no-control-regex */
/* eslint-disable indent */

import fs from "fs";
import crypto from "crypto";
import EventEmitter from "events";

import { ConnectionState, DisplayCommunicator } from "./DisplayCommunicator.js";

import logger from "./utils/logger.js";
import { ErrorCode, SuccessCode } from "./utils/ReturnCodes.js";
import { DeviceFile, DeviceFont } from "./utils/Types.js";
import { Program } from "./ProgramPlanner/Program.js";

/**
 * DisplayDeviceクラス
 * Huidu LED表示装置を制御するためのメインクラスです。
 *
 * このクラスは以下の機能を提供します：
 * - デバイスへの接続/切断
 * - プログラムの追加/更新/切り替え
 * - ファイルのアップロード/削除
 * - 明るさ、デバイス名などの設定変更
 * - デバイス情報の取得
 *
 * @extends EventEmitter
 * @fires DisplayDevice#uploadProgress - ファイルアップロード進捗
 * @fires DisplayDevice#connectionStateChange - 接続状態変更
 */
class DisplayDevice extends EventEmitter {
	/** デバイス名 */
	name: string;
	/** デバイスのモデル名 */
	model: string;
	/** 通信を管理するDisplayCommunicatorインスタンス */
	private comm: DisplayCommunicator;
	/** デバイスのIPアドレス */
	address: string;

	/**
	 * DisplayDeviceインスタンスを作成します
	 * @param address - デバイスのIPアドレス
	 * @param port - 接続ポート番号
	 * @param model - デバイスのモデル名（オプション）
	 */
	constructor(address: string, port: number, model: string = null) {
		super();

		this.model = model;

		this.comm = new DisplayCommunicator(address, port);
		this.address = this.comm.address;
		this.comm.on("uploadProgress", progress => this.emit("uploadProgress", progress));
		this.comm.on("connectionStateChange", async state => {
			switch (state) {
				case ConnectionState.CONNECTED: this.name = await this.getName();
			}

			this.emit("connectionStateChange", state);
		});
	}

	/**
	 * デバイスへの接続を初期化します
	 * @throws 既に接続中または接続設定中の場合はエラーをスロー
	 */
	init = (): void => {
		if (this.comm.connectionState === ConnectionState.SETTING_UP || this.comm.connectionState === ConnectionState.CONNECTED) {
			throw new Error(ErrorCode.ALREADY_CONNECTING);
		}

		this.comm.connect();
	};

	/**
	 * デバイスとの接続を切断します
	 * @throws 既に切断されている場合はエラーをスロー
	 */
	deinit = (): void => {
		if (this.comm.connectionState === ConnectionState.DISCONNECTED) {
			throw new Error(ErrorCode.ALREADY_DISCONNECTED);
		}

		this.comm.disconnect();
	};

	/**
	 * デバイス名を取得します
	 * @returns デバイス名
	 * @throws 接続されていない場合はエラーをスロー
	 */
	getName = async (): Promise<string> => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			throw new Error(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("GetDeviceName", 600);
			return (obj.name["@_value"]);
		}
		catch (e) {
			throw new Error(e);
		}
	};

	/**
	 * デバイス名を設定します
	 * @param name - 新しいデバイス名（1-15文字）
	 * @returns 成功した場合はtrue
	 * @throws デバイス名が無効、または接続されていない場合はエラーをスロー
	 */
	setName = async (name: string): Promise<boolean> => new Promise<boolean>(async (resolve, reject) => {
		if (!name.length || name.length > 15) {
			reject(new Error(ErrorCode.ARGUMENT_INVALID));
			return;
		}

		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		const payload = {
			"@_method": "SetDeviceName",
			"name": {
				"@_value": name
			}
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("SetDeviceName", reject, resolver, 600);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
		}

	});

	/**
	 * ディスプレイの明るさを設定します
	 * @param brigth - 明るさ（1-100の範囲）
	 * @returns 設定した明るさの値
	 * @throws 明るさの値が範囲外、またはデバイスがビジーの場合はエラーをスロー
	 */
	setBrightness = (brigth: number) => new Promise<number>(async (resolve, reject) => {
		if (brigth < 1 || brigth > 100) {
			reject(new Error(ErrorCode.ARGUMENT_INVALID));
			return;
		}

		if (this.comm.connectionState === ConnectionState.BUSY) {
			reject(ErrorCode.BUSY);
			return;
		}

		const payload = {
			"@_method": "SetLuminancePloy",
			"mode": {
				"@_value": "default"
			},
			"default": {
				"@_value": brigth
			},
			"ploy": {
				"item": {
					"@_enable": "false",
					"@_start": "08:00:00",
					"@_percent": 100
				}
			},
			"sensor": {
				"@_max": 100,
				"@_time": 5,
				"@_min": 1
			}
		};

		const resolver = () => {
			resolve(brigth);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("SetLuminancePloy", reject, resolver, 600);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
		}
	});

	/**
	 * 現在のディスプレイの明るさを取得します
	 * @returns 明るさの値（1-100）
	 * @throws 接続されていない場合はエラーをスロー
	 */
	getBrightness = () => new Promise<number>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("GetLuminancePloy", 600);
			resolve(obj.default["@_value"]);
		}
		catch (e) {
			reject(e);
		}
	});

	/**
	 * デバイスの詳細情報を取得します
	 * @returns デバイス情報を含むオブジェクト
	 * @throws 接続されていない場合はエラーをスロー
	 */
	getDeviceInfo = () => new Promise<object>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("GetDeviceInfo", 600);
			resolve(obj);
		}
		catch (e) {
			reject(e);
		}
	});

	getNetworkInfo = () => new Promise<number>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("GetNetworkInfo", 600);
			resolve(obj);
		}
		catch (e) {
			reject(e);
		}
	});

	//TODO: Create interface for eth settings
	setEth = () => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		const payload = {
			"@_method": "SetEth0Info",
			eth: {
				"@_valid": true,
				enable: {
					"@_value": true,
				},
				dhcp: {
					"@_auto": true,
				},
				address: {}
			}
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("SetEth0Info", reject, resolver, 10000);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
		}

	});

	getProgram = () => new Promise<string>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("GetProgram", 600);
			resolve(JSON.stringify(obj));
		}
		catch (e) {
			reject(e);
		}
	});

	/**
	 * デバイスで表示するプログラムを切り替えます
	 * @param programGuid - 切り替え先のプログラムのGUID
	 * @param programIndex - プログラムのインデックス番号
	 * @returns 成功した場合はtrue
	 * @throws 接続されていない場合はエラーをスロー
	 */
	switchProgram = (programGuid: string, programIndex: number) => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		const payload = {
			"@_method": "SwitchProgram",
			"program": {
				"@_guid": programGuid,
				"@_index": programIndex,
			}
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("SwitchProgram", reject, resolver, 10000);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
		}

	});

	/**
	 * デバイスに新しいプログラムを追加します
	 * @param program - 追加するProgramオブジェクト
	 * @returns 成功した場合はtrue
	 * @throws 接続されていない場合はエラーをスロー
	 */
	addProgram = (program: Program) => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(new Error(ErrorCode.BUSY));
			return;
		}

		const payload = {
			"@_method": "AddProgram",
			"screen": program.generate()
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		this.comm.queue.push("AddProgram", reject, resolver, 500);
		await this.comm.socketWritePromise(packet)
			.catch(() => reject(new Error(ErrorCode.GENERIC)));
	});

	/**
	 * デバイス上の既存のプログラムを更新します
	 * @param program - 更新するProgramオブジェクト
	 * @returns 成功した場合はtrue
	 * @throws 接続されていない場合はエラーをスロー
	 */
	updateProgram = (program: Program) => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(new Error(ErrorCode.BUSY));
			return;
		}

		const payload = {
			"@_method": "UpdateProgram",
			"program": program.generateUpdate()
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		this.comm.queue.push("UpdateProgram", reject, resolver, 500);
		await this.comm.socketWritePromise(packet)
			.catch(() => reject(new Error(ErrorCode.GENERIC)));
	});

	setBootLogo = async (name: string): Promise<boolean> => new Promise<boolean>(async (resolve, reject) => {
		const payload = {
			"@_method": "SetBootLogoName",
			"logo": {
				"@_name": name,
				"@_md5": ""
			}
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("SetBootLogoName", reject, resolver, 600);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
		}

	});

	listFonts = () => new Promise<DeviceFont[]>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("GetAllFontInfo", 600);
			const fonts: DeviceFont[] = [];

			for (const font of obj.fonts.font) {
				fonts.push({
					name: font["@_name"],
					file: font["@_file"],
					bold: font["@_bold"] === "true",
					underline: font["@_underline"] === "true",
					italic: font["@_italic"] === "true"
				});
			}

			resolve(fonts);
		}
		catch (e) {
			reject(e);
		}
	});

	reloadAllFonts = () => new Promise<number>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("ReloadAllFonts", 600);
			resolve(obj);
		}
		catch (e) {
			reject(e);
		}
	});

	/**
	 * デバイスに保存されているファイルの一覧を取得します
	 * @returns ファイル情報の配列
	 * @throws 接続されていない場合はエラーをスロー
	 */
	listFiles = async (): Promise<DeviceFile[]> => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			throw new Error(ErrorCode.BUSY);
		}

		try {
			const result: DeviceFile[] = [];
			const arr = await this.comm.sdkCmdGet("GetFiles", 600);
			if (arr) {
				for (const obj of arr.files.file) {
					result.push({ name: obj["@_name"], size: obj["@_size"], type: obj["@_type"], md5: obj["@_md5"] });
				}
			}
			return result;
		}
		catch (e) {
			throw new Error(e);
		}
	};

	/**
	 * デバイスにファイルをアップロードします
	 * サポートされるファイル形式：画像（bmp, jpg, png, gif等）、動画、フォント、バイナリ、XML
	 *
	 * @param filePath - アップロードするファイルのパスまたはBufferオブジェクト
	 * @param fileName - オプション：ファイル名。未指定の場合はパスから自動取得
	 * @returns 成功メッセージ
	 * @throws ファイル名が無効、ファイル形式が不正、または既にアップロード中の場合はエラーをスロー
	 * @fires DisplayDevice#uploadProgress - アップロード進捗（0-100%）
	 */
	uploadFile = (filePath: string | Buffer, fileName: string = null) => new Promise<string>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED || this.comm.queue.exist("AddFiles")) {
			reject(ErrorCode.BUSY);
			return;
		}

		let file: Buffer = null;
		if (typeof filePath === "string") {
			try {
				file = await fs.promises.readFile(filePath);

				if (!fileName) {
					logger.debug("Filename not predefined - creating");

					const tmpFilePath = filePath.split(/[\\/]/);
					fileName = tmpFilePath[tmpFilePath.length - 1];
					fileName = fileName.replace(/[^\x00-\x7F]/g, "");
					console.log("Created filename: " + fileName);
				}
			}
			catch (e) {
				reject(e);
				return;
			}
		}
		else {
			file = filePath;

			if (!fileName) {
				reject(ErrorCode.INVALID_FILENAME);
				return;
			}
		}

		if (fileName.match(/[^\x00-\x7F]/g)) {
			reject(ErrorCode.INVALID_FILENAME);
			return;
		}

		const allowedExtensions = {
			0: ["bmp", "jpg", "jpeg", "png", "ico", "gif", "tif", "tif"],
			1: ["mp3", "swf", "f4v", "trp", "wmv", "asf", "mpeg", "webm", "asx", "rm", "rmvb", "mp4", "3gp", "mov", "m4v", "avi", "dat", "mkv", "flv", "vob", "ts"],
			2: ["ttc", "ttf", "bdf"],
			3: ["bin"],
			4: ["xml"]
		};

		const tmpFileExt = fileName.split(".");
		const fileExt = tmpFileExt[tmpFileExt.length - 1];

		let fileType: number = null;
		for (const [key, extensions] of Object.entries(allowedExtensions)) {
			if (extensions.includes(fileExt)) {
				fileType = parseInt(key);
				break;
			}
		}

		if (fileType === null) {
			reject(ErrorCode.INVALID_FILETYPE);
			return;
		}

		const fileMd5 = crypto.createHash("md5").update(file).digest("hex");
		const packet = this.comm.constructFileTransferPacket(fileName, file.length, fileType, fileMd5);

		const resolver = async () => {
			try {
				await this.comm.transferFile(file);
				await this.comm.endFileTransfer();

				resolve(SuccessCode.FILE_TRANSFER_OK);
			} catch (e) {
				reject(e);
			}
			finally {
				this.comm.changeConnectionState(ConnectionState.CONNECTED);
			}
		};

		try {
			this.comm.changeConnectionState(ConnectionState.BUSY);
			this.comm.queue.push("AddFiles", reject, resolver, 10000);
			await this.comm.socketWritePromise(packet, true);
		}
		catch (e) {
			reject(e);
		}
	});

	/**
	 * デバイスから1つ以上のファイルを削除します
	 * @param files - 削除するファイル名（文字列または文字列配列）
	 * @returns 成功した場合はtrue
	 * @throws ファイルが見つからない、または接続されていない場合はエラーをスロー
	 */
	//TODO: Handle multiple files
	deleteFiles = (files: string | Array<string>): Promise<boolean> => new Promise(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		const createFilesList = (files: string | Array<string>) => {
			if (typeof (files) === "string") {
				return [{ "@_name": files }];
			}
			else {
				const array: { "@_name": string }[] = [];
				files.forEach((file: string) => {
					array.push({ "@_name": file });
				});
				return array;
			}
		};

		const payload = {
			"@_method": "DeleteFiles",
			"files": {
				"file": createFilesList(files)
			}
		};

		// eslint-disable-next-line @typescript-eslint/no-explicit-any
		const resolver = (data: any) => {
			if (data["@_result"] === "kFileNotFound") {
				reject(ErrorCode.FILE_NOT_FOUND); // file not found
				return;
			}
			else {
				resolve(true);
				return;
			}
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("DeleteFiles", reject, resolver, 10000);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
			return;
		}
	});

	/**
	 * デバイスを再起動します
	 * @param delay - 再起動までの遅延時間（秒）、デフォルトは10秒
	 * @returns 成功した場合はtrue
	 * @throws 接続されていない場合はエラーをスロー
	 */
	reboot = (delay = 10) => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		const payload = {
			"@_method": "Reboot",
			"@_delay": delay,
		};

		const resolver = () => {
			resolve(true);
		};

		const packet = this.comm.constructSdkTckPacket(payload);

		try {
			this.comm.queue.push("Reboot", reject, resolver, 10000);
			await this.comm.socketWritePromise(packet);
		}
		catch (e) {
			reject(e);
		}

	});

	/**
	 * ディスプレイをオフにします（表示を消します）
	 * @returns 成功した場合はtrue
	 * @throws 接続されていない場合はエラーをスロー
	 */
	turnOff = () => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("CloseScreen", 600);
			resolve(obj);
		}
		catch (e) {
			reject(e);
		}
	});

	/**
	 * ディスプレイをオンにします（表示を開始します）
	 * @returns 成功した場合はtrue
	 * @throws 接続されていない場合はエラーをスロー
	 */
	turnOn = () => new Promise<boolean>(async (resolve, reject) => {
		if (this.comm.connectionState !== ConnectionState.CONNECTED) {
			reject(ErrorCode.BUSY);
			return;
		}

		try {
			const obj = await this.comm.sdkCmdGet("OpenScreen", 600);
			resolve(obj);
		}
		catch (e) {
			reject(e);
		}
	});
}

export default DisplayDevice;