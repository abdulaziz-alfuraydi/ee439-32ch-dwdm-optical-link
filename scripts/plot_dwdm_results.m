%% EE439 Optical Communications — Publication-Quality DWDM Plotter (MATLAB R2025b)
% ==============================================================================
% Ready to run immediately on this Windows machine (MATLAB R2025b detected).
% STRICT ZERO-FABRICATION POLICY:
%   This script ONLY plots YOUR REAL exported OptiSystem CSV files located in
%   `../results/`. Templates with empty cells are skipped safely.
%
% Expected CSVs inside `results/` (matching `results/templates/*.csv`):
%   1. wdm_analyzer_channels.csv   -> Fig 1: Signal Power, Noise Power & OSNR (32 Extended C-band ch)
%   2. ber_channels_1_16_32.csv    -> Fig 2: Max Q-Factor & Min BER (Ch 1, 16 [Center Pair], 32)
%   3. sweep_fiber_length.csv      -> Fig 3: Q-Factor & Min BER vs. SMF_Distance_km (Loop_Count / Total_Physical_Fiber_km)
%   4. sweep_input_power.csv       -> Fig 4: Q-Factor & OSNR vs. Tx_Output_Power_dBm (Post-MUX Launch = Tx - 2 dB)
%
% How to run from MATLAB Command Window:
%   cd('C:\Users\Hp\.gemini\antigravity\scratch\EE439_DWDM_Project\scripts')
%   plot_dwdm_results

clear; clc; close all;

scriptDir = fileparts(mfilename('fullpath'));
projectDir = fileparts(scriptDir);
dataDir = fullfile(projectDir, 'results');
outDir  = fullfile(projectDir, 'results', 'figures');
if ~exist(outDir, 'dir'), mkdir(outDir); end

set(0, 'DefaultAxesFontName', 'Arial');
set(0, 'DefaultAxesFontSize', 11);
set(0, 'DefaultLineLineWidth', 1.8);

plottedCount = 0;

%% 1. 32-Channel WDM Analyzer: Signal Power, Noise Power, and OSNR
fWdm = fullfile(dataDir, 'wdm_analyzer_channels.csv');
if isfile(fWdm)
    T = readtable(fWdm);
    valid = ~isnan(T.Signal_Power_dBm) & ~isnan(T.Noise_Power_dBm) & ~isnan(T.OSNR_dB);
    T = T(valid, :);
    if ~isempty(T)
        fig = figure('Color', 'w', 'Position', [100 100 960 640]);
        tiledlayout(2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');

        nexttile;
        plot(T.Channel, T.Signal_Power_dBm, '-o', 'Color', [0.11 0.31 0.85], 'MarkerSize', 5, 'DisplayName', 'Signal Power (dBm)');
        hold on;
        plot(T.Channel, T.Noise_Power_dBm, '-s', 'Color', [0.39 0.45 0.55], 'MarkerSize', 4.5, 'DisplayName', 'Noise Power (dBm)');
        maskTarget = ismember(T.Channel, [1 16 32]);
        scatter(T.Channel(maskTarget), T.Signal_Power_dBm(maskTarget), 55, [0.86 0.15 0.15], 'filled', 'DisplayName', 'Monitored (Ch 1, 16, 32)');
        grid on; ylabel('Optical Power (dBm)');
        title('32-Channel DWDM Optical Power & OSNR (Measured in OptiSystem)');
        legend('Location', 'best');

        nexttile;
        plot(T.Channel, T.OSNR_dB, '-^', 'Color', [0.02 0.47 0.34], 'MarkerSize', 5.5, 'DisplayName', 'Measured OSNR (dB)');
        hold on;
        meanOSNR = mean(T.OSNR_dB);
        flatOSNR = max(T.OSNR_dB) - min(T.OSNR_dB);
        yline(meanOSNR, ':', 'Color', [0.06 0.46 0.43], 'LineWidth', 1.4, ...
            'DisplayName', sprintf('Mean = %.2f dB (\\Delta = %.2f dB)', meanOSNR, flatOSNR));
        scatter(T.Channel(maskTarget), T.OSNR_dB(maskTarget), 60, [0.86 0.15 0.15], 'filled', 'HandleVisibility', 'off');
        grid on; xlabel('DWDM Channel Number (Ch 1 = 193.1 THz ... Ch 32 = 196.2 THz)');
        ylabel('OSNR (dB)'); xticks(1:2:32);
        legend('Location', 'best');

        exportgraphics(fig, fullfile(outDir, 'fig01_wdm_32ch_power_osnr.png'), 'Resolution', 300);
        exportgraphics(fig, fullfile(outDir, 'fig01_wdm_32ch_power_osnr.pdf'), 'ContentType', 'vector');
        fprintf('[SAVED] fig01_wdm_32ch_power_osnr (.png & .pdf)\n');
        plottedCount = plottedCount + 1;
    else
        fprintf('[SKIP] %s contains no measured numeric rows yet.\n', fWdm);
    end
end

%% 2. BER Analyzer Comparison: Channels 1, 16, and 32
fBer = fullfile(dataDir, 'ber_channels_1_16_32.csv');
if isfile(fBer)
    T = readtable(fBer);
    valid = ~isnan(T.Max_Q_Factor) & ~isnan(T.Min_BER);
    T = T(valid, :);
    if ~isempty(T)
        fig = figure('Color', 'w', 'Position', [120 120 960 420]);
        tiledlayout(1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
        labels = arrayfun(@(c, f) sprintf('Ch %d (%.1f THz)', c, f), T.Channel, T.Frequency_THz, 'UniformOutput', false);

        nexttile;
        b = bar(T.Max_Q_Factor, 0.52);
        b.FaceColor = 'flat';
        colors = [0.15 0.39 0.92; 0.86 0.15 0.15; 0.02 0.59 0.41];
        for k = 1:min(height(T), 3), b.CData(k,:) = colors(k,:); end
        hold on;
        yline(6.0, '--', 'Color', [0.71 0.33 0.04], 'LineWidth', 1.5, 'DisplayName', 'Q = 6 Threshold');
        xticklabels(labels); ylabel('Max Q-Factor'); title('Max Q-Factor (Ch 1, 16, 32)');
        grid on; legend('Location', 'southeast');

        nexttile;
        berClamped = max(T.Min_BER, 1e-40);
        semilogy(1:height(T), berClamped, '-o', 'Color', [0.49 0.23 0.93], 'MarkerFaceColor', [0.49 0.23 0.93], 'MarkerSize', 7);
        hold on;
        yline(1e-9, '--', 'Color', [0.71 0.33 0.04], 'LineWidth', 1.5, 'DisplayName', 'BER = 10^{-9}');
        xticks(1:height(T)); xticklabels(labels);
        ylabel('Minimum BER (Log Scale)'); title('Min BER (Ch 1, 16, 32)');
        grid on; legend('Location', 'best');

        exportgraphics(fig, fullfile(outDir, 'fig02_target_channels_q_ber.png'), 'Resolution', 300);
        exportgraphics(fig, fullfile(outDir, 'fig02_target_channels_q_ber.pdf'), 'ContentType', 'vector');
        fprintf('[SAVED] fig02_target_channels_q_ber (.png & .pdf)\n');
        plottedCount = plottedCount + 1;
    else
        fprintf('[SKIP] %s contains no measured numeric rows yet.\n', fBer);
    end
end

%% 3. Fiber Length / Loop Control Sweep
fLen = fullfile(dataDir, 'sweep_fiber_length.csv');
if isfile(fLen)
    T = readtable(fLen);
    if ismember('SMF_Distance_km', T.Properties.VariableNames)
        distVec = T.SMF_Distance_km;
    elseif ismember('Fiber_Length_km', T.Properties.VariableNames)
        distVec = T.Fiber_Length_km;
    else
        distVec = nan(height(T), 1);
    end
    valid = ~isnan(distVec) & ~isnan(T.Q_Ch1) & ~isnan(T.Q_Ch16) & ~isnan(T.Q_Ch32);
    T = T(valid, :);
    distVec = distVec(valid);
    if ~isempty(T)
        hasDcfLen = ismember('Total_Physical_Fiber_km', T.Properties.VariableNames) && ...
            any(~isnan(T.Total_Physical_Fiber_km)) && any(T.Total_Physical_Fiber_km > distVec);
        if hasDcfLen
            xDistLabel = 'SMF Transmission Distance (km) [Total Physical w/ DCF: 60–240 km]';
        else
            xDistLabel = 'SMF Transmission Distance (km)';
        end

        fig = figure('Color', 'w', 'Position', [140 140 1000 430]);
        tiledlayout(1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

        nexttile;
        plot(distVec, T.Q_Ch1, '-o', 'Color', [0.15 0.39 0.92], 'DisplayName', 'Ch 1 (193.1 THz)'); hold on;
        plot(distVec, T.Q_Ch16, '-s', 'Color', [0.86 0.15 0.15], 'DisplayName', 'Ch 16 (194.6 THz, Center Pair)');
        plot(distVec, T.Q_Ch32, '-^', 'Color', [0.02 0.59 0.41], 'DisplayName', 'Ch 32 (196.2 THz)');
        yline(6.0, '--', 'Color', [0.71 0.33 0.04], 'LineWidth', 1.4, 'DisplayName', 'Q = 6 Limit');
        grid on; xlabel(xDistLabel); ylabel('Max Q-Factor');
        title('Q-Factor vs. SMF Transmission Distance'); legend('Location', 'best');

        nexttile;
        semilogy(distVec, max(T.BER_Ch1, 1e-40), '-o', 'Color', [0.15 0.39 0.92], 'DisplayName', 'Ch 1'); hold on;
        semilogy(distVec, max(T.BER_Ch16, 1e-40), '-s', 'Color', [0.86 0.15 0.15], 'DisplayName', 'Ch 16 (Center Pair)');
        semilogy(distVec, max(T.BER_Ch32, 1e-40), '-^', 'Color', [0.02 0.59 0.41], 'DisplayName', 'Ch 32');
        yline(1e-9, '--', 'Color', [0.71 0.33 0.04], 'LineWidth', 1.4, 'DisplayName', 'BER = 10^{-9}');
        grid on; xlabel(xDistLabel); ylabel('Min BER (Log Scale)');
        title('Min BER vs. SMF Transmission Distance'); legend('Location', 'best');

        exportgraphics(fig, fullfile(outDir, 'fig03_sweep_fiber_length.png'), 'Resolution', 300);
        exportgraphics(fig, fullfile(outDir, 'fig03_sweep_fiber_length.pdf'), 'ContentType', 'vector');
        fprintf('[SAVED] fig03_sweep_fiber_length (.png & .pdf)\n');
        plottedCount = plottedCount + 1;
    end
end

%% 4. Transmitter Output Power Sweep (ASE Noise vs. Fiber Nonlinearity Trade-Off)
fPwr = fullfile(dataDir, 'sweep_input_power.csv');
if isfile(fPwr)
    T = readtable(fPwr);
    if ismember('Tx_Output_Power_dBm', T.Properties.VariableNames)
        pwrVec = T.Tx_Output_Power_dBm;
        xPwrLabel = 'Transmitter Output Power per Channel (dBm) [Post-MUX Launch = Tx - 2 dB]';
    elseif ismember('Launch_Power_dBm', T.Properties.VariableNames)
        pwrVec = T.Launch_Power_dBm;
        xPwrLabel = 'Launch Power per Channel (dBm)';
    else
        pwrVec = nan(height(T), 1);
        xPwrLabel = 'Power (dBm)';
    end
    valid = ~isnan(pwrVec) & ~isnan(T.Q_Ch1) & ~isnan(T.Q_Ch16) & ~isnan(T.Q_Ch32);
    T = T(valid, :);
    pwrVec = pwrVec(valid);
    if ~isempty(T)
        fig = figure('Color', 'w', 'Position', [160 160 920 480]);
        yyaxis left;
        plot(pwrVec, T.Q_Ch1, '-o', 'Color', [0.15 0.39 0.92], 'DisplayName', 'Q Ch 1'); hold on;
        plot(pwrVec, T.Q_Ch16, '-s', 'Color', [0.86 0.15 0.15], 'LineWidth', 2.2, 'DisplayName', 'Q Ch 16 (Center Pair Ch 16–17)');
        plot(pwrVec, T.Q_Ch32, '-^', 'Color', [0.02 0.59 0.41], 'DisplayName', 'Q Ch 32');
        yline(6.0, '--', 'Color', [0.71 0.33 0.04], 'LineWidth', 1.4, 'DisplayName', 'Q = 6 Threshold');
        ylabel('Max Q-Factor');

        if ismember('OSNR_Ch16_dB', T.Properties.VariableNames) && any(~isnan(T.OSNR_Ch16_dB))
            yyaxis right;
            plot(pwrVec, T.OSNR_Ch16_dB, '--d', 'Color', [0.06 0.46 0.43], 'DisplayName', 'OSNR Ch 16 (dB)');
            ylabel('OSNR (dB)');
        end

        grid on; xlabel(xPwrLabel);
        title('Power Sweep Trade-Off: ASE Noise vs. Kerr Nonlinearities');
        legend('Location', 'best');

        exportgraphics(fig, fullfile(outDir, 'fig04_sweep_launch_power.png'), 'Resolution', 300);
        exportgraphics(fig, fullfile(outDir, 'fig04_sweep_launch_power.pdf'), 'ContentType', 'vector');
        fprintf('[SAVED] fig04_sweep_launch_power (.png & .pdf)\n');
        plottedCount = plottedCount + 1;
    end
end

if plottedCount == 0
    fprintf('\n[INFO] No measured OptiSystem CSV files found yet in:\n  %s\n', dataDir);
    fprintf('Copy the templates from results\\templates\\ into results\\, fill your real OptiSystem values, and re-run.\n');
else
    fprintf('\nDone! Generated %d publication-quality figure set(s) in:\n  %s\n', plottedCount, outDir);
end
