/**
 * Huidu SDK - Huidu LED表示デバイスを制御するためのNode.js SDK
 *
 * このSDKは、Huidu製のLED表示装置との通信を行い、
 * プログラムの作成、デバイスの制御、ファイル転送などの機能を提供します。
 */

import { DisplayCommunicator, ConnectionState } from "./DisplayCommunicator.js";
import DisplayDevice from "./DisplayDevice.js";
import {Program} from "./ProgramPlanner/Program.js";
import BaseComponent from "./ProgramPlanner/BaseComponent.js";
import ImageComponent from "./ProgramPlanner/ImageComponent.js";
import ParkingSpacesComponent from "./ProgramPlanner/ParkingSpacesComponent.js";
import TextComponent from "./ProgramPlanner/TextComponent.js";
import { DeviceFile } from "./utils/Types.js";

// 主要なクラスと型をエクスポート
export { DisplayCommunicator, DisplayDevice, Program, BaseComponent, ImageComponent, ParkingSpacesComponent, TextComponent, DeviceFile, ConnectionState };