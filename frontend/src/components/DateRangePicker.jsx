import React, { useState } from 'react';
import { Calendar, ChevronDown } from 'lucide-react';
import { format } from 'date-fns';

const DateRangePicker = ({ startDate, endDate, onChange }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [tempStartDate, setTempStartDate] = useState(startDate);
  const [tempEndDate, setTempEndDate] = useState(endDate);

  const formatDate = (date) => {
    return format(date, 'MMM dd, yyyy HH:mm');
  };

  const handleApply = () => {
    onChange({
      start: tempStartDate,
      end: tempEndDate
    });
    setIsOpen(false);
  };

  const handleCancel = () => {
    setTempStartDate(startDate);
    setTempEndDate(endDate);
    setIsOpen(false);
  };

  const presetRanges = [
    {
      label: 'Last Hour',
      getValue: () => ({
        start: new Date(Date.now() - 60 * 60 * 1000),
        end: new Date()
      })
    },
    {
      label: 'Last 6 Hours',
      getValue: () => ({
        start: new Date(Date.now() - 6 * 60 * 60 * 1000),
        end: new Date()
      })
    },
    {
      label: 'Last 24 Hours',
      getValue: () => ({
        start: new Date(Date.now() - 24 * 60 * 60 * 1000),
        end: new Date()
      })
    },
    {
      label: 'Last 7 Days',
      getValue: () => ({
        start: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000),
        end: new Date()
      })
    }
  ];

  const handlePresetClick = (preset) => {
    const range = preset.getValue();
    setTempStartDate(range.start);
    setTempEndDate(range.end);
  };

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center space-x-2 px-3 py-2 border border-gray-300 rounded-md text-sm bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
      >
        <Calendar className="h-4 w-4 text-gray-500" />
        <span className="text-gray-700">
          {formatDate(startDate)} - {formatDate(endDate)}
        </span>
        <ChevronDown className="h-4 w-4 text-gray-500" />
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-96 bg-white border border-gray-200 rounded-lg shadow-lg z-50">
          <div className="p-4">
            <div className="grid grid-cols-2 gap-4 mb-4">
              {/* Preset Ranges */}
              <div>
                <h4 className="text-sm font-medium text-gray-900 mb-2">Quick Select</h4>
                <div className="space-y-1">
                  {presetRanges.map((preset, index) => (
                    <button
                      key={index}
                      onClick={() => handlePresetClick(preset)}
                      className="w-full text-left px-2 py-1 text-sm text-gray-700 hover:bg-gray-100 rounded"
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Custom Date Inputs */}
              <div>
                <h4 className="text-sm font-medium text-gray-900 mb-2">Custom Range</h4>
                <div className="space-y-2">
                  <div>
                    <label className="block text-xs text-gray-600 mb-1">Start Date</label>
                    <input
                      type="datetime-local"
                      value={tempStartDate.toISOString().slice(0, 16)}
                      onChange={(e) => setTempStartDate(new Date(e.target.value))}
                      className="w-full px-2 py-1 text-xs border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-primary-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-600 mb-1">End Date</label>
                    <input
                      type="datetime-local"
                      value={tempEndDate.toISOString().slice(0, 16)}
                      onChange={(e) => setTempEndDate(new Date(e.target.value))}
                      className="w-full px-2 py-1 text-xs border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-primary-500"
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex justify-end space-x-2 pt-3 border-t border-gray-200">
              <button
                onClick={handleCancel}
                className="px-3 py-1 text-sm text-gray-600 hover:text-gray-800"
              >
                Cancel
              </button>
              <button
                onClick={handleApply}
                className="px-3 py-1 text-sm bg-primary-600 text-white rounded hover:bg-primary-700"
              >
                Apply
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Overlay to close dropdown when clicking outside */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40"
          onClick={() => setIsOpen(false)}
        />
      )}
    </div>
  );
};

export default DateRangePicker;
