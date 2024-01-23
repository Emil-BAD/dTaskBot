import {combineReducers} from "@reduxjs/toolkit";
import offers from "./offers";
import tasks from "./tasks";
export default combineReducers({
    offers,
    tasks
});