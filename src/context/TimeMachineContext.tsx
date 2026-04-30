/*
 * 文件说明：时间机器上下文。
 * 作用：提供跨组件共享状态，让页面按选定日期或全局上下文联动刷新。
 */

import React, { createContext, useContext, useEffect, useState } from 'react';

interface TimeMachineContextType {
  selectedDate: string; // 'today' | 'YYYY-MM-DD'
  setSelectedDate: (date: string) => void;
  isHistoryMode: boolean;
  todayStr: string;
}

const TimeMachineContext = createContext<TimeMachineContextType>({
  selectedDate: 'today',
  setSelectedDate: () => {},
  isHistoryMode: false,
  todayStr: '',
});

export const useTimeMachine = () => useContext(TimeMachineContext);

function formatDateLabel(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate(),
  ).padStart(2, '0')}`;
}

export const TimeMachineProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [todayStr, setTodayStr] = useState(() => formatDateLabel(new Date()));
  const [selectedDate, setSelectedDate] = useState('today');

  const isHistoryMode = selectedDate !== 'today';

  useEffect(() => {
    let timerId: number | null = null;

    const scheduleNextTick = () => {
      const now = new Date();
      const nextMidnight = new Date(now);
      nextMidnight.setHours(24, 0, 0, 0);
      const delay = Math.max(1_000, nextMidnight.getTime() - now.getTime() + 50);
      timerId = window.setTimeout(() => {
        setTodayStr(formatDateLabel(new Date()));
        scheduleNextTick();
      }, delay);
    };

    scheduleNextTick();
    return () => {
      if (timerId !== null) {
        window.clearTimeout(timerId);
      }
    };
  }, []);

  return (
    <TimeMachineContext.Provider
      value={{ selectedDate, setSelectedDate, isHistoryMode, todayStr }}
    >
      {children}
    </TimeMachineContext.Provider>
  );
};
