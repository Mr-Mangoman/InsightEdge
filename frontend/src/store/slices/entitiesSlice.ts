import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface Entity {
  id: string;
  name: string;
  sector: string;
  score: number;
  lastUpdated: string;
}

interface EntitiesState {
  entities: Entity[];
  loading: boolean;
  error: string | null;
}

const initialState: EntitiesState = {
  entities: [],
  loading: false,
  error: null,
};

const entitiesSlice = createSlice({
  name: 'entities',
  initialState,
  reducers: {
    setEntities: (state, action: PayloadAction<Entity[]>) => {
      state.entities = action.payload;
    },
    setLoading: (state, action: PayloadAction<boolean>) => {
      state.loading = action.payload;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
  },
});

export const { setEntities, setLoading, setError } = entitiesSlice.actions;
export default entitiesSlice.reducer;
