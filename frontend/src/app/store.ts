import { configureStore } from "@reduxjs/toolkit";
import complaintsReducer from "../features/complaints/complaintsSlice";
import draftReducer from "../features/drafts/draftSlice";

export const store = configureStore({
  reducer: {
    complaints: complaintsReducer,
    draft: draftReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
