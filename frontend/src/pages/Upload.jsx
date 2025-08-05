import React from 'react';
import { Upload as UploadIcon } from 'lucide-react';

const Upload = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Upload</h1>
        <p className="text-gray-600">Upload log files for analysis</p>
      </div>
      
      <div className="card">
        <div className="text-center py-12">
          <UploadIcon className="h-16 w-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">File Upload</h3>
          <p className="text-gray-500">This page will be implemented in the File Upload Component task</p>
        </div>
      </div>
    </div>
  );
};

export default Upload;
