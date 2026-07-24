import { createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import axios from "axios";
import { apiClient } from "../../api/client";
import type { CompletenessResult, DraftFieldsUpdate, DraftSession, DuplicateMatch } from "./types";

function extractErrorMessage(err: unknown, fallback: string): string {
  if (axios.isAxiosError(err) && typeof err.response?.data?.detail === "string") {
    return err.response.data.detail;
  }
  return fallback;
}

interface DraftState {
  current: DraftSession | null;
  loading: boolean;
  sending: boolean;
  uploading: boolean;
  saving: boolean;
  error: string | null;
  completeness: CompletenessResult | null;
  duplicates: DuplicateMatch[];
  checkingInsights: boolean;
}

const initialState: DraftState = {
  current: null,
  loading: false,
  sending: false,
  uploading: false,
  saving: false,
  error: null,
  completeness: null,
  duplicates: [],
  checkingInsights: false,
};

export const startDraft = createAsyncThunk("draft/start", async () => {
  const response = await apiClient.post<DraftSession>("/drafts");
  return response.data;
});

export const sendChatMessage = createAsyncThunk(
  "draft/sendMessage",
  async ({ draftId, content }: { draftId: string; content: string }) => {
    const response = await apiClient.post<DraftSession>(`/drafts/${draftId}/messages`, {
      content,
    });
    return response.data;
  },
);

export const uploadDocument = createAsyncThunk(
  "draft/uploadDocument",
  async ({ draftId, file }: { draftId: string; file: File }, { rejectWithValue }) => {
    const formData = new FormData();
    formData.append("file", file);
    try {
      const response = await apiClient.post<DraftSession>(
        `/drafts/${draftId}/documents`,
        formData,
      );
      return response.data;
    } catch (err) {
      return rejectWithValue(extractErrorMessage(err, "Failed to process document"));
    }
  },
);

export const updateDraftFields = createAsyncThunk(
  "draft/updateFields",
  async ({ draftId, changes }: { draftId: string; changes: DraftFieldsUpdate }) => {
    const response = await apiClient.patch<DraftSession>(`/drafts/${draftId}`, changes);
    return response.data;
  },
);

export const saveDraft = createAsyncThunk("draft/save", async (draftId: string) => {
  const response = await apiClient.post(`/drafts/${draftId}/save`);
  return response.data;
});

export const checkInsights = createAsyncThunk(
  "draft/checkInsights",
  async (draftId: string) => {
    const [completeness, duplicates] = await Promise.all([
      apiClient.get<CompletenessResult>(`/drafts/${draftId}/completeness`),
      apiClient.get<DuplicateMatch[]>(`/drafts/${draftId}/duplicates`),
    ]);
    return { completeness: completeness.data, duplicates: duplicates.data };
  },
);

const draftSlice = createSlice({
  name: "draft",
  initialState,
  reducers: {
    resetDraft(state) {
      state.current = null;
      state.error = null;
      state.completeness = null;
      state.duplicates = [];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(startDraft.pending, (state) => {
        state.loading = true;
      })
      .addCase(startDraft.fulfilled, (state, action: PayloadAction<DraftSession>) => {
        state.loading = false;
        state.current = action.payload;
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.sending = true;
        state.error = null;
      })
      .addCase(sendChatMessage.fulfilled, (state, action: PayloadAction<DraftSession>) => {
        state.sending = false;
        state.current = action.payload;
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.sending = false;
        state.error = action.error.message ?? "Failed to send message";
      })
      .addCase(updateDraftFields.fulfilled, (state, action: PayloadAction<DraftSession>) => {
        state.current = action.payload;
      })
      .addCase(uploadDocument.pending, (state) => {
        state.uploading = true;
        state.error = null;
      })
      .addCase(uploadDocument.fulfilled, (state, action: PayloadAction<DraftSession>) => {
        state.uploading = false;
        state.current = action.payload;
      })
      .addCase(uploadDocument.rejected, (state, action) => {
        state.uploading = false;
        state.error = (action.payload as string) ?? "Failed to process document";
      })
      .addCase(saveDraft.pending, (state) => {
        state.saving = true;
        state.error = null;
      })
      .addCase(saveDraft.fulfilled, (state) => {
        state.saving = false;
        state.current = null;
      })
      .addCase(saveDraft.rejected, (state, action) => {
        state.saving = false;
        state.error = action.error.message ?? "Failed to save complaint";
      })
      .addCase(checkInsights.pending, (state) => {
        state.checkingInsights = true;
      })
      .addCase(checkInsights.fulfilled, (state, action) => {
        state.checkingInsights = false;
        state.completeness = action.payload.completeness;
        state.duplicates = action.payload.duplicates;
      })
      .addCase(checkInsights.rejected, (state) => {
        state.checkingInsights = false;
      });
  },
});

export const { resetDraft } = draftSlice.actions;
export default draftSlice.reducer;
