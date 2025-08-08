/**
 * Sensor Data Form Component
 * Form for submitting new sensor data to the fog node (simulating IoT devices)
 */

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { useToast } from "@/hooks/use-toast";
import { cn } from "@/lib/utils";
import { 
  Send, 
  Thermometer, 
  Heart, 
  Activity, 
  Droplets,
  User,
  Smartphone,
  CheckCircle,
  AlertTriangle
} from "lucide-react";
import { fogNodeAPI, SensorData, SensorDataResponse, getHealthStatus } from "@/lib/api";

// Validation schema
const sensorDataSchema = z.object({
  device_id: z.string().min(1, "Device ID is required").max(50, "Device ID too long"),
  patient_id: z.string().optional(),
  temperature: z.coerce.number().min(30).max(45).optional(),
  heart_rate: z.coerce.number().min(20).max(250).optional(),
  blood_pressure_systolic: z.coerce.number().min(60).max(300).optional(),
  blood_pressure_diastolic: z.coerce.number().min(30).max(200).optional(),
  oxygen_saturation: z.coerce.number().min(60).max(100).optional(),
});

type FormData = z.infer<typeof sensorDataSchema>;

interface SensorDataFormProps {
  onDataSubmitted?: (response: SensorDataResponse) => void;
  className?: string;
}

export function SensorDataForm({ onDataSubmitted, className }: SensorDataFormProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [lastResponse, setLastResponse] = useState<SensorDataResponse | null>(null);
  const { toast } = useToast();

  const form = useForm<FormData>({
    resolver: zodResolver(sensorDataSchema),
    defaultValues: {
      device_id: `device_${Math.random().toString(36).substr(2, 6)}`,
      patient_id: "",
      temperature: undefined,
      heart_rate: undefined,
      blood_pressure_systolic: undefined,
      blood_pressure_diastolic: undefined,
      oxygen_saturation: undefined,
    },
  });

  const generateRandomData = () => {
    const randomData = {
      device_id: `device_${Math.random().toString(36).substr(2, 6)}`,
      patient_id: `patient_${Math.random().toString(36).substr(2, 4)}`,
      temperature: Number((36.0 + Math.random() * 2.5).toFixed(1)),
      heart_rate: Math.floor(60 + Math.random() * 40),
      blood_pressure_systolic: Math.floor(110 + Math.random() * 30),
      blood_pressure_diastolic: Math.floor(70 + Math.random() * 20),
      oxygen_saturation: Number((95 + Math.random() * 5).toFixed(1)),
    };

    // Set diastolic to be lower than systolic
    if (randomData.blood_pressure_diastolic >= randomData.blood_pressure_systolic) {
      randomData.blood_pressure_diastolic = randomData.blood_pressure_systolic - 20;
    }

    form.reset(randomData);
  };

  const generateAnomalousData = () => {
    const anomalousData = {
      device_id: `device_${Math.random().toString(36).substr(2, 6)}`,
      patient_id: `patient_${Math.random().toString(36).substr(2, 4)}`,
      temperature: Math.random() > 0.5 ? 39.8 : 35.2, // High fever or hypothermia
      heart_rate: Math.random() > 0.5 ? 140 : 45, // Tachycardia or bradycardia
      blood_pressure_systolic: Math.random() > 0.5 ? 190 : 85, // Hypertension or hypotension
      blood_pressure_diastolic: Math.random() > 0.5 ? 110 : 50,
      oxygen_saturation: Number((88 + Math.random() * 3).toFixed(1)), // Low oxygen
    };

    form.reset(anomalousData);
  };

  const onSubmit = async (data: FormData) => {
    setIsSubmitting(true);
    
    try {
      // Prepare data for submission
      const sensorData: Omit<SensorData, 'id'> = {
        device_id: data.device_id,
        patient_id: data.patient_id,
        timestamp: new Date().toISOString(),
        temperature: data.temperature,
        heart_rate: data.heart_rate,
        blood_pressure_systolic: data.blood_pressure_systolic,
        blood_pressure_diastolic: data.blood_pressure_diastolic,
        oxygen_saturation: data.oxygen_saturation,
      };

      // Remove undefined values
      Object.keys(sensorData).forEach(key => {
        if (sensorData[key as keyof typeof sensorData] === undefined) {
          delete sensorData[key as keyof typeof sensorData];
        }
      });

      const response = await fogNodeAPI.submitSensorData(sensorData);
      
      setLastResponse(response);
      onDataSubmitted?.(response);

      // Show success toast
      toast({
        title: "Data Submitted Successfully",
        description: `Sensor data processed by fog node. Quality score: ${response.data_quality_score.toFixed(2)}`,
      });

      // Reset form with new device ID
      form.reset({
        device_id: `device_${Math.random().toString(36).substr(2, 6)}`,
        patient_id: "",
        temperature: undefined,
        heart_rate: undefined,
        blood_pressure_systolic: undefined,
        blood_pressure_diastolic: undefined,
        oxygen_saturation: undefined,
      });

    } catch (error) {
      console.error('Error submitting sensor data:', error);
      toast({
        title: "Submission Failed",
        description: error instanceof Error ? error.message : "Failed to submit sensor data",
        variant: "destructive",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Card className={cn("", className)}>
      <CardHeader>
        <CardTitle className="flex items-center space-x-2">
          <Smartphone className="h-5 w-5" />
          <span>IoT Sensor Data Simulator</span>
        </CardTitle>
        <p className="text-sm text-muted-foreground">
          Submit new health sensor data to the fog node for processing
        </p>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Quick Actions */}
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={generateRandomData}
            className="text-xs"
          >
            Generate Normal Data
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={generateAnomalousData}
            className="text-xs text-health-warning"
          >
            Generate Anomalous Data
          </Button>
        </div>

        <Separator />

        {/* Form */}
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            {/* Device Information */}
            <div className="space-y-3">
              <h4 className="text-sm font-medium flex items-center space-x-2">
                <User className="h-4 w-4" />
                <span>Device Information</span>
              </h4>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="device_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Device ID *</FormLabel>
                      <FormControl>
                        <Input {...field} placeholder="device_001" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="patient_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Patient ID</FormLabel>
                      <FormControl>
                        <Input {...field} placeholder="patient_123" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>

            <Separator />

            {/* Health Metrics */}
            <div className="space-y-3">
              <h4 className="text-sm font-medium flex items-center space-x-2">
                <Activity className="h-4 w-4" />
                <span>Health Metrics</span>
              </h4>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="temperature"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="flex items-center space-x-2">
                        <Thermometer className="h-3 w-3" />
                        <span>Temperature (°C)</span>
                      </FormLabel>
                      <FormControl>
                        <Input 
                          {...field} 
                          type="number" 
                          step="0.1" 
                          min="30" 
                          max="45"
                          placeholder="37.2" 
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="heart_rate"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="flex items-center space-x-2">
                        <Heart className="h-3 w-3" />
                        <span>Heart Rate (BPM)</span>
                      </FormLabel>
                      <FormControl>
                        <Input 
                          {...field} 
                          type="number" 
                          min="20" 
                          max="250"
                          placeholder="72" 
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="blood_pressure_systolic"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Systolic BP (mmHg)</FormLabel>
                      <FormControl>
                        <Input 
                          {...field} 
                          type="number" 
                          min="60" 
                          max="300"
                          placeholder="120" 
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="blood_pressure_diastolic"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Diastolic BP (mmHg)</FormLabel>
                      <FormControl>
                        <Input 
                          {...field} 
                          type="number" 
                          min="30" 
                          max="200"
                          placeholder="80" 
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="oxygen_saturation"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel className="flex items-center space-x-2">
                        <Droplets className="h-3 w-3" />
                        <span>Oxygen Saturation (%)</span>
                      </FormLabel>
                      <FormControl>
                        <Input 
                          {...field} 
                          type="number" 
                          step="0.1" 
                          min="60" 
                          max="100"
                          placeholder="98.5" 
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>

            {/* Submit Button */}
            <Button 
              type="submit" 
              disabled={isSubmitting}
              className="w-full"
            >
              {isSubmitting ? (
                <>
                  <div className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-background border-t-transparent" />
                  Processing...
                </>
              ) : (
                <>
                  <Send className="mr-2 h-4 w-4" />
                  Submit to Fog Node
                </>
              )}
            </Button>
          </form>
        </Form>

        {/* Last Response */}
        {lastResponse && (
          <>
            <Separator />
            <div className="space-y-3">
              <h4 className="text-sm font-medium">Last Processing Result</h4>
              <Alert>
                <CheckCircle className="h-4 w-4" />
                <AlertDescription className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span>Data Quality Score:</span>
                    <Badge 
                      variant="outline" 
                      className={getHealthStatus(lastResponse.data_quality_score).color}
                    >
                      {(lastResponse.data_quality_score * 100).toFixed(1)}%
                    </Badge>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <span>Anomaly Detected:</span>
                    <Badge 
                      variant="outline" 
                      className={lastResponse.anomaly_detected ? "text-health-warning" : "text-fog-active"}
                    >
                      {lastResponse.anomaly_detected ? (
                        <>
                          <AlertTriangle className="h-3 w-3 mr-1" />
                          Yes
                        </>
                      ) : (
                        <>
                          <CheckCircle className="h-3 w-3 mr-1" />
                          No
                        </>
                      )}
                    </Badge>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <span>Forwarded to Cloud:</span>
                    <Badge variant="outline">
                      {lastResponse.forwarded_to_cloud ? "Yes" : "No"}
                    </Badge>
                  </div>
                  
                  <div className="text-xs text-muted-foreground">
                    Sensor ID: {lastResponse.sensor_data_id} | 
                    Processed: {new Date(lastResponse.processing_timestamp).toLocaleTimeString()}
                  </div>
                </AlertDescription>
              </Alert>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}