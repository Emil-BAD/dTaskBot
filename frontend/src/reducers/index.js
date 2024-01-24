import {combineReducers} from "@reduxjs/toolkit";
import offers from "./offers";
import tasks from "./tasks";
import users from "./users";
export default combineReducers({
    offers,
    tasks,
    users
});