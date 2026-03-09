/**
 * useSpeechOutput Hook - Manages text-to-speech playback
 */

import { useState, useCallback, useRef } from 'react';
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

type PlaybackState = 'idle' | 'playing' | 'paused' | 'loading';

interface SpeechOutputState {
  state: PlaybackState;
  progress: number;
  duration: number;
  speed: number;
  error: string | null;
}

interface UseSpeechOutputReturn extends SpeechOutputState {
  speak: (text: string, language?: string) => Promise<void>;
  pause: () => void;
  resume: () => void;
  stop: () => void;
  setSpeed: (speed: number) => void;
}

export function useSpeechOutput(): UseSpeechOutputReturn {
  const [state, setState] = useState<SpeechOutputState>({
    state: 'idle',
    progress: 0,
    duration: 0,
    speed: 1.0,
    error: null,
  });

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const progressIntervalRef = useRef<number | null>(null);

  // Update progress
  const updateProgress = useCallback(() => {
    if (audioRef.current) {
      const progress = (audioRef.current.currentTime / audioRef.current.duration) * 100;
      setState(prev => ({ ...prev, progress: isNaN(progress) ? 0 : progress }));
    }
  }, []);

  // Start progress tracking
  const startProgressTracking = useCallback(() => {
    if (progressIntervalRef.current) {
      clearInterval(progressIntervalRef.current);
    }
    progressIntervalRef.current = window.setInterval(updateProgress, 100);
  }, [updateProgress]);

  // Stop progress tracking
  const stopProgressTracking = useCallback(() => {
    if (progressIntervalRef.current) {
      clearInterval(progressIntervalRef.current);
      progressIntervalRef.current = null;
    }
  }, []);

  // Speak text
  const speak = useCallback(
    async (text: string, language: string = 'en') => {
      try {
        setState(prev => ({ ...prev, state: 'loading', error: null }));

        // Stop any existing playback
        if (audioRef.current) {
          audioRef.current.pause();
          audioRef.current = null;
        }
        stopProgressTracking();

        // Call TTS API
        const response = await axios.post(
          `${API_BASE_URL}/speech/synthesize`,
          {
            text,
            language,
            speed: state.speed,
          }
        );

        // Create audio from base64
        const audioData = `data:audio/wav;base64,${response.data.audio}`;
        const audio = new Audio(audioData);
        audioRef.current = audio;

        // Set up event listeners
        audio.onloadedmetadata = () => {
          setState(prev => ({
            ...prev,
            duration: audio.duration,
          }));
        };

        audio.onplay = () => {
          setState(prev => ({ ...prev, state: 'playing' }));
          startProgressTracking();
        };

        audio.onpause = () => {
          setState(prev => ({ ...prev, state: 'paused' }));
          stopProgressTracking();
        };

        audio.onended = () => {
          setState(prev => ({ ...prev, state: 'idle', progress: 0 }));
          stopProgressTracking();
        };

        audio.onerror = () => {
          setState(prev => ({
            ...prev,
            state: 'idle',
            error: 'Failed to play audio',
          }));
          stopProgressTracking();
        };

        // Start playback
        await audio.play();
      } catch (error) {
        console.error('TTS failed:', error);
        setState(prev => ({
          ...prev,
          state: 'idle',
          error: 'Voice output unavailable',
        }));
      }
    },
    [state.speed, startProgressTracking, stopProgressTracking]
  );

  // Pause playback
  const pause = useCallback(() => {
    if (audioRef.current && state.state === 'playing') {
      audioRef.current.pause();
    }
  }, [state.state]);

  // Resume playback
  const resume = useCallback(() => {
    if (audioRef.current && state.state === 'paused') {
      audioRef.current.play();
    }
  }, [state.state]);

  // Stop playback
  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    stopProgressTracking();
    setState(prev => ({ ...prev, state: 'idle', progress: 0 }));
  }, [stopProgressTracking]);

  // Set playback speed
  const setSpeed = useCallback((speed: number) => {
    setState(prev => ({ ...prev, speed }));
    if (audioRef.current) {
      audioRef.current.playbackRate = speed;
    }
  }, []);

  return {
    ...state,
    speak,
    pause,
    resume,
    stop,
    setSpeed,
  };
}
