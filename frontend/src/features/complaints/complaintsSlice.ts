import { createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import { apiClient } from "../../api/client";
import type { Complaint, ComplaintCreateInput } from "./types";

interface ComplaintsState {
  items: Complaint[];
  status: "idle" | "loading" | "succeeded" | "failed";
  error: string | null;
  creating: boolean;
  createError: string | null;
}

const initialState: ComplaintsState = {
  items: [],
  status: "idle",
  error: null,
  creating: false,
  createError: null,
};

export const fetchComplaints = createAsyncThunk("complaints/fetchAll", async () => {
  const response = await apiClient.get<Complaint[]>("/complaints");
  return response.data;
});

export const createComplaint = createAsyncThunk(
  "complaints/create",
  async (input: ComplaintCreateInput) => {
    const response = await apiClient.post<Complaint>("/complaints", input);
    return response.data;
  },
);

export const updateComplaint = createAsyncThunk(
  "complaints/update",
  async ({ id, changes }: { id: string; changes: Partial<Complaint> }) => {
    const response = await apiClient.patch<Complaint>(`/complaints/${id}`, changes);
    return response.data;
  },
);

const complaintsSlice = createSlice({
  name: "complaints",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchComplaints.pending, (state) => {
        state.status = "loading";
        state.error = null;
      })
      .addCase(fetchComplaints.fulfilled, (state, action: PayloadAction<Complaint[]>) => {
        state.status = "succeeded";
        state.items = action.payload;
      })
      .addCase(fetchComplaints.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message ?? "Failed to load complaints";
      })
      .addCase(createComplaint.pending, (state) => {
        state.creating = true;
        state.createError = null;
      })
      .addCase(createComplaint.fulfilled, (state, action: PayloadAction<Complaint>) => {
        state.creating = false;
        state.items.unshift(action.payload);
      })
      .addCase(createComplaint.rejected, (state, action) => {
        state.creating = false;
        state.createError = action.error.message ?? "Failed to create complaint";
      })
      .addCase(updateComplaint.fulfilled, (state, action: PayloadAction<Complaint>) => {
        const index = state.items.findIndex((c) => c.id === action.payload.id);
        if (index !== -1) state.items[index] = action.payload;
      });
  },
});

export default complaintsSlice.reducer;
