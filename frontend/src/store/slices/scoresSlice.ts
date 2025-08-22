import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface Score {
  entityId: string;
  score: number;
  confidence: number;
  timestamp: string;
}

interface ScoresState {
  scores: Record<string, Score>;
  loading: boolean;
  error: string | null;
}

const initialState: ScoresState = {
  scores: {},
  loading: false,
  error: null,
};

const scoresSlice = createSlice({
  name: 'scores',
  initialState,
  reducers: {
    setScore: (state, action: PayloadAction<Score>) => {
      state.scores[action.payload.entityId] = action.payload;
    },
    setScores: (state, action: PayloadAction<Score[]>) => {
      action.payload.forEach(score => {
        state.scores[score.entityId] = score;
      });
    },
    setLoading: (state, action: PayloadAction<boolean>) => {
      state.loading = action.payload;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
  },
});

export const { setScore, setScores, setLoading, setError } = scoresSlice.actions;
export default scoresSlice.reducer;
