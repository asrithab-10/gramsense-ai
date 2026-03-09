/**
 * useSpeechInput Hook - Manages voice recording and transcription
 */

import { useState, useCallback, useRef } from 'react';
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface VoiceState {
  isRecording: boolean;
  isProcessing: boolean;
  audioLevel: number;
  transcription: string;
  confidence: number;
  error: string | null;
}

interface UseSpeechInputReturn extends VoiceState {
  startRecording: () => Promise<void>;
  stopRecording: () => Promise<void>;
  cancelRecording: () => void;
  clearTranscription: () => void;
}

export function useSpeechInput(language: string = 'en'): UseSpeechInputReturn {
  const [state, setState] = useState<VoiceState>({
    isRecording: false,
    isProcessing: false,
    audioLevel: 0,
    transcription: '',
    confidence: 0,
    error: null,
  });

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animationFrameRef = useRef<number | null>(null);

  // Start recording
  const startRecording = useCallback(async () => {
    try {
      setState(prev => ({ ...prev, error: null, transcription: '', confidence: 0 }));

      // Request microphone access
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      // Set up audio context for level visualization
      audioContextRef.current = new AudioContext();
      const source = audioContextRef.current.createMediaStreamSource(stream);
      analyserRef.current = audioContextRef.current.createAnalyser();
      analyserRef.current.fftSize = 256;
      source.connect(analyserRef.current);

      // Start level monitoring
      const updateAudioLevel = () => {
        if (!analyserRef.current) return;

        const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount);
        analyserRef.current.getByteFrequencyData(dataArray);

        const average = dataArray.reduce((a, b) => a + b) / dataArray.length;
        const level = Math.min(100, (average / 255) * 100);

        setState(prev => ({ ...prev, audioLevel: level }));
        animationFrameRef.current = requestAnimationFrame(updateAudioLevel);
      };
      updateAudioLevel();

      // Set up media recorder
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.start();
      setState(prev => ({ ...prev, isRecording: true }));
    } catch (error) {
      console.error('Failed to start recording:', error);
      setState(prev => ({
        ...prev,
        error: 'Failed to access microphone. Please check permissions.',
      }));
    }
  }, []);

  // Stop recording and transcribe
  const stopRecording = useCallback(async () => {
    if (!mediaRecorderRef.current) return;

    return new Promise<void>((resolve) => {
      const mediaRecorder = mediaRecorderRef.current!;

      mediaRecorder.onstop = async () => {
        // Stop audio level monitoring
        if (animationFrameRef.current) {
          cancelAnimationFrame(animationFrameRef.current);
        }
        if (audioContextRef.current) {
          audioContextRef.current.close();
        }

        setState(prev => ({ ...prev, isRecording: false, isProcessing: true, audioLevel: 0 }));

        try {
          // Create audio blob
          const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/wav' });

          // Convert to base64
          const reader = new FileReader();
          reader.onloadend = async () => {
            const base64Audio = (reader.result as string).split(',')[1];

            try {
              // Send to API for transcription
              const response = await axios.post(
                `${API_BASE_URL}/speech/transcribe`,
                {
                  audio: base64Audio,
                  language: language,
                  format: 'wav',
                }
              );

              setState(prev => ({
                ...prev,
                isProcessing: false,
                transcription: response.data.text,
                confidence: response.data.confidence,
                error: response.data.error || null,
              }));
            } catch (error) {
              console.error('Transcription failed:', error);
              setState(prev => ({
                ...prev,
                isProcessing: false,
                error: 'Transcription failed. Please try again or type your input.',
              }));
            }
          };

          reader.readAsDataURL(audioBlob);
        } catch (error) {
          console.error('Failed to process audio:', error);
          setState(prev => ({
            ...prev,
            isProcessing: false,
            error: 'Failed to process audio.',
          }));
        }

        resolve();
      };

      mediaRecorder.stop();

      // Stop all tracks
      mediaRecorder.stream.getTracks().forEach(track => track.stop());
    });
  }, [language]);

  // Cancel recording
  const cancelRecording = useCallback(() => {
    if (mediaRecorderRef.current && state.isRecording) {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());

      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }

      setState({
        isRecording: false,
        isProcessing: false,
        audioLevel: 0,
        transcription: '',
        confidence: 0,
        error: null,
      });
    }
  }, [state.isRecording]);

  // Clear transcription
  const clearTranscription = useCallback(() => {
    setState(prev => ({
      ...prev,
      transcription: '',
      confidence: 0,
      error: null,
    }));
  }, []);

  return {
    ...state,
    startRecording,
    stopRecording,
    cancelRecording,
    clearTranscription,
  };
}
