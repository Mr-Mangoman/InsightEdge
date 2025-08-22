import { configureStore } from '@reduxjs/toolkit';
import entitiesReducer from './slices/entitiesSlice';
import alertsReducer from './slices/alertsSlice';
import scoresReducer from './slices/scoresSlice';

export const store = configureStore({
  reducer: {
    entities: entitiesReducer,
    alerts: alertsReducer,
    scores: scoresReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['persist/PERSIST'],
      },
    }),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
