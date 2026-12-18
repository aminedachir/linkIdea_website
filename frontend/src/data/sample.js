// Realistic sample data for the Phase 1 presentation.
// Text lives in the locale files under "sample.*" (looked up by id).
// Phase 5 replaces this with API responses with the same shape.
import { Cpu, Sprout, HeartPulse, GraduationCap, Zap, ShoppingBag } from 'lucide-react';

export const categoryIcons = {
  tech: Cpu, agri: Sprout, health: HeartPulse, education: GraduationCap, energy: Zap, commerce: ShoppingBag,
};

export const stats = [
  { key: 'projects', value: 420 },
  { key: 'investors', value: 85 },
  { key: 'owners', value: 640 },
  { key: 'connections', value: 310 },
];

export const sampleProjects = [
  { id: 'p1', category: 'agri', stage: 'mvp', amount: 5000000, location: 'setif' },
  { id: 'p2', category: 'health', stage: 'prototype', amount: 3000000, location: 'algiers' },
  { id: 'p3', category: 'energy', stage: 'idea', amount: 8000000, location: 'oran' },
];

export const sampleInvestors = [
  { id: 'i1', min: 2000000, max: 10000000, location: 'algiers' },
  { id: 'i2', min: 5000000, max: 25000000, location: 'oran' },
  { id: 'i3', min: 1000000, max: 6000000, location: 'constantine' },
];

export const sampleArticles = [
  { id: 'a1', date: '2026-10-28' },
  { id: 'a2', date: '2026-10-14' },
  { id: 'a3', date: '2026-09-30' },
];
