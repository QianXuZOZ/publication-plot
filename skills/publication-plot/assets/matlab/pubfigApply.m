function pubfigApply(fig, cfg)
%PUBFIGAPPLY Apply deterministic publication styling to a MATLAB figure.

if nargin < 1 || isempty(fig)
    fig = gcf;
end
if nargin < 2 || isempty(cfg)
    cfg = pubfigConfig("ieee-column", "ggsci-aaas");
end
if ~isgraphics(fig, 'figure')
    error('pubfigApply:InvalidFigure', 'The first input must be a figure handle.');
end

set(fig, 'Color', cfg.BackgroundColor, 'Units', cfg.Units);
pos = fig.Position;
set(fig, 'Position', [pos(1:2), cfg.Width, cfg.Height]);
set(fig, 'PaperUnits', cfg.Units, 'PaperSize', [cfg.Width cfg.Height], ...
    'PaperPosition', [0 0 cfg.Width cfg.Height], 'InvertHardcopy', 'off');

allText = findall(fig, 'Type', 'text');
for k = 1:numel(allText)
    styleText(allText(k), cfg, cfg.FontSize);
end

axesHandles = findall(fig, 'Type', 'axes');
for a = numel(axesHandles):-1:1
    ax = axesHandles(a);
    if strcmpi(string(getTag(ax)), "pubfig-preserve")
        continue;
    end
    styleAxes(ax, cfg);
    styleSeries(ax, cfg);
end

legends = findall(fig, 'Type', 'legend');
for k = 1:numel(legends)
    lgd = legends(k);
    if strcmpi(string(getTag(lgd)), "pubfig-preserve")
        continue;
    end
    [legendText, legendInterpreter] = prepareTextProperty(lgd, 'String', cfg);
    setIfProp(lgd, 'String', legendText);
    setIfProp(lgd, 'FontName', cfg.FontName);
    setIfProp(lgd, 'FontSize', cfg.LegendFontSize);
    setIfProp(lgd, 'Interpreter', legendInterpreter);
    setIfProp(lgd, 'Box', 'off');
end

colorbars = findall(fig, 'Type', 'colorbar');
for k = 1:numel(colorbars)
    cb = colorbars(k);
    if strcmpi(string(getTag(cb)), "pubfig-preserve")
        continue;
    end
    setIfProp(cb, 'FontName', cfg.FontName);
    setIfProp(cb, 'FontSize', cfg.ColorbarFontSize);
    setIfProp(cb, 'TickLabelInterpreter', cfg.Interpreter);
    setIfProp(cb, 'LineWidth', cfg.AxesLineWidth);
    if isprop(cb, 'Label') && isgraphics(cb.Label)
        styleText(cb.Label, cfg, cfg.ColorbarFontSize);
    end
end

allObjects = findall(fig);
for k = 1:numel(allObjects)
    if strcmpi(getObjectType(allObjects(k)), 'heatmap') && ...
            ~strcmpi(string(getTag(allObjects(k))), "pubfig-preserve")
        setIfProp(allObjects(k), 'FontName', cfg.FontName);
        setIfProp(allObjects(k), 'FontSize', cfg.FontSize);
    end
end
drawnow;
end

function styleAxes(ax, cfg)
preservedTextState = capturePreservedSemanticText(ax);
setIfProp(ax, 'FontName', cfg.FontName);
setIfProp(ax, 'FontSize', cfg.FontSize);
setIfProp(ax, 'LineWidth', cfg.AxesLineWidth);
setIfProp(ax, 'TickDir', 'in');
setIfProp(ax, 'TickLabelInterpreter', cfg.Interpreter);
setIfProp(ax, 'Box', 'on');
setIfProp(ax, 'Layer', 'top');
setIfProp(ax, 'Color', cfg.BackgroundColor);
setIfProp(ax, 'XColor', [0.15 0.15 0.15]);
setIfProp(ax, 'YColor', [0.15 0.15 0.15]);
setIfProp(ax, 'ZColor', [0.15 0.15 0.15]);
grid(ax, cfg.Grid);

styleRulers(ax, cfg);

textHandles = findall(ax, 'Type', 'text');
for k = 1:numel(textHandles)
    styleText(textHandles(k), cfg, cfg.FontSize);
end

% Apply semantic text sizes last so the generic text pass cannot reset them.
styleText(ax.XLabel, cfg, cfg.XLabelFontSize);
styleText(ax.YLabel, cfg, cfg.YLabelFontSize);
styleText(ax.ZLabel, cfg, cfg.ZLabelFontSize);
styleText(ax.Title, cfg, cfg.TitleFontSize);
restorePreservedTextState(preservedTextState);

function styleRulers(ax, cfg)
rulerNames = {'XAxis', 'YAxis', 'ZAxis'};
for r = 1:numel(rulerNames)
    if ~isprop(ax, rulerNames{r})
        continue;
    end
    rulers = ax.(rulerNames{r});
    for k = 1:numel(rulers)
        setIfProp(rulers(k), 'FontName', cfg.FontName);
        setIfProp(rulers(k), 'FontSize', cfg.FontSize);
        setIfProp(rulers(k), 'Color', [0.15 0.15 0.15]);
        setIfProp(rulers(k), 'TickLabelInterpreter', cfg.Interpreter);
    end
end
end
end

function states = capturePreservedSemanticText(ax)
handles = [ax.XLabel; ax.YLabel; ax.ZLabel; ax.Title];
states = cell(0, 2);
propertyNames = {'FontName','FontSize','FontSizeMode', ...
    'Interpreter','FontWeight','Color'};
for k = 1:numel(handles)
    h = handles(k);
    if ~isgraphics(h) || ~strcmpi(string(getTag(h)), "pubfig-preserve")
        continue;
    end
    values = struct();
    for p = 1:numel(propertyNames)
        name = propertyNames{p};
        if isprop(h, name)
            values.(name) = h.(name);
        end
    end
    states(end + 1, :) = {h, values}; %#ok<AGROW>
end
end

function restorePreservedTextState(states)
restoreOrder = {'FontName','Interpreter','FontWeight','Color', ...
    'FontSize','FontSizeMode'};
for k = 1:size(states, 1)
    h = states{k, 1};
    values = states{k, 2};
    if ~isgraphics(h)
        continue;
    end
    for p = 1:numel(restoreOrder)
        name = restoreOrder{p};
        if isfield(values, name)
            setIfProp(h, name, values.(name));
        end
    end
end
end

function styleText(h, cfg, fontSize)
if isempty(h) || ~isgraphics(h) || strcmpi(string(getTag(h)), "pubfig-preserve")
    return;
end
[textValue, interpreter] = prepareTextProperty(h, 'String', cfg);
setIfProp(h, 'String', textValue);
setIfProp(h, 'FontName', cfg.FontName);
setIfProp(h, 'FontSizeMode', 'manual');
setIfProp(h, 'FontSize', fontSize);
setIfProp(h, 'Interpreter', interpreter);
setIfProp(h, 'Color', [0.10 0.10 0.10]);
end

function styleSeries(ax, cfg)
children = flipud(ax.Children(:));
seriesIndex = 0;
styleTypes = {'line','stair','errorbar','scatter','bar','area','histogram','stem'};
markerControlledTypes = {'line','stair','errorbar','stem'};
for k = 1:numel(children)
    obj = children(k);
    if strcmpi(string(getTag(obj)), "pubfig-preserve")
        continue;
    end
    if isReferenceLine(obj)
        setIfProp(obj, 'Color', cfg.ReferenceColor);
        setIfProp(obj, 'LineStyle', cfg.ReferenceLineStyle);
        setIfProp(obj, 'LineWidth', cfg.ReferenceLineWidth);
        styleObjectText(obj, cfg);
        continue;
    end
    objectType = lower(getObjectType(obj));
    if ~any(strcmp(objectType, styleTypes))
        continue;
    end
    seriesIndex = seriesIndex + 1;
    colorIndex = mod(seriesIndex - 1, size(cfg.Colors, 1)) + 1;
    lineStyleIndex = mod(seriesIndex - 1, numel(cfg.LineStyles)) + 1;
    markerIndex = mod(seriesIndex - 1, numel(cfg.Markers)) + 1;
    color = cfg.Colors(colorIndex, :);
    applySeriesColor(obj, objectType, color);
    setIfProp(obj, 'LineWidth', cfg.LineWidth);
    setIfProp(obj, 'LineStyle', cfg.LineStyles{lineStyleIndex});

    if any(strcmp(objectType, markerControlledTypes))
        if cfg.AddMarkers
            setIfProp(obj, 'Marker', cfg.Markers{markerIndex});
            setIfProp(obj, 'MarkerSize', cfg.MarkerSize);
            setIfProp(obj, 'MarkerEdgeColor', color);
            setIfProp(obj, 'MarkerFaceColor', 'none');
            applySparseMarkers(obj);
        else
            setIfProp(obj, 'Marker', 'none');
        end
    end
end
end

function applySeriesColor(obj, objectType, color)
if isprop(obj, 'Color')
    try
        obj.Color = color;
    catch
    end
end
if any(strcmp(objectType, {'bar','area','histogram'}))
    setIfProp(obj, 'FaceColor', color);
    setIfProp(obj, 'EdgeColor', max(0, color * 0.72));
elseif strcmp(objectType, 'scatter')
    setIfProp(obj, 'CData', color);
    setIfProp(obj, 'MarkerEdgeColor', color);
end
end

function applySparseMarkers(obj)
if ~isprop(obj, 'MarkerIndices') || ~isprop(obj, 'XData')
    return;
end
try
    n = numel(obj.XData);
    if n > 12
        obj.MarkerIndices = unique(round(linspace(1, n, min(8, n))));
    end
catch
end
end

function tf = isReferenceLine(obj)
tf = isa(obj, 'matlab.graphics.chart.decoration.ConstantLine');
end

function styleObjectText(obj, cfg)
if isprop(obj, 'Label')
    [labelText, interpreter] = prepareTextProperty(obj, 'Label', cfg);
    setIfProp(obj, 'Label', labelText);
    setIfProp(obj, 'FontName', cfg.FontName);
    setIfProp(obj, 'FontSize', cfg.LegendFontSize);
    setIfProp(obj, 'Interpreter', interpreter);
end
end

function [displayValue, interpreter] = prepareTextProperty(obj, propertyName, cfg)
currentValue = getProperty(obj, propertyName);
sourceKey = ['pubfigSource_' propertyName];
appliedKey = ['pubfigApplied_' propertyName];
sourceValue = currentValue;
if isappdata(obj, sourceKey) && isappdata(obj, appliedKey) && ...
        isequaln(currentValue, getappdata(obj, appliedKey))
    sourceValue = getappdata(obj, sourceKey);
end

interpreter = effectiveInterpreter(cfg.Interpreter, sourceValue);
displayValue = sourceValue;
if strcmpi(interpreter, 'tex') && containsCjk(sourceValue)
    displayValue = applyMixedFontRuns(sourceValue, cfg.FontName, cfg.CjkFontName);
end
setIfProp(obj, propertyName, displayValue);
setappdata(obj, sourceKey, sourceValue);
setappdata(obj, appliedKey, displayValue);
end

function interpreter = effectiveInterpreter(configuredInterpreter, textValue)
interpreter = configuredInterpreter;
if containsCjk(textValue) && ~strcmpi(configuredInterpreter, 'tex')
    interpreter = 'tex';
end
end

function tf = containsCjk(value)
tf = false;
values = textValueList(value);
for k = 1:numel(values)
    text = values{k};
    i = 1;
    while i <= numel(text)
        if text(i) == '\'
            i = skipControlSequence(text, i);
            continue;
        end
        code = double(text(i));
        if isCjkCode(code) || (code >= hex2dec('D840') && code <= hex2dec('DBFF'))
            tf = true;
            return;
        end
        i = i + 1;
    end
end
end

function values = textValueList(value)
values = {};
if ischar(value)
    for k = 1:size(value, 1)
        values{end + 1} = value(k, :); %#ok<AGROW>
    end
elseif isstring(value)
    for k = 1:numel(value)
        values{end + 1} = char(value(k)); %#ok<AGROW>
    end
elseif iscell(value)
    for k = 1:numel(value)
        values = [values, textValueList(value{k})]; %#ok<AGROW>
    end
end
end

function displayValue = applyMixedFontRuns(value, latinFont, cjkFont)
if ischar(value)
    if size(value, 1) <= 1
        displayValue = applyMixedFontLine(value, latinFont, cjkFont);
    else
        rows = cell(size(value, 1), 1);
        for k = 1:size(value, 1)
            rows{k} = applyMixedFontLine(value(k, :), latinFont, cjkFont);
        end
        displayValue = char(rows);
    end
elseif isstring(value)
    displayValue = strings(size(value));
    for k = 1:numel(value)
        displayValue(k) = string(applyMixedFontLine(char(value(k)), latinFont, cjkFont));
    end
elseif iscell(value)
    displayValue = value;
    for k = 1:numel(value)
        displayValue{k} = applyMixedFontRuns(value{k}, latinFont, cjkFont);
    end
else
    displayValue = value;
end
end

function output = applyMixedFontLine(text, latinFont, cjkFont)
parts = cell(1, max(1, 2 * numel(text)));
partCount = 0;
activeFont = '';
i = 1;
while i <= numel(text)
    if text(i) == '\'
        commandEnd = skipControlSequence(text, i);
        partCount = partCount + 1;
        parts{partCount} = text(i:commandEnd - 1);
        i = commandEnd;
        continue;
    end

    code = double(text(i));
    if isCjkCode(code) || (code >= hex2dec('D840') && code <= hex2dec('DBFF'))
        nextFont = cjkFont;
    else
        nextFont = latinFont;
    end
    if ~strcmp(activeFont, nextFont)
        partCount = partCount + 1;
        parts{partCount} = ['\fontname{' nextFont '}'];
        activeFont = nextFont;
    end
    partCount = partCount + 1;
    parts{partCount} = text(i);
    i = i + 1;
end
output = [parts{1:partCount}];
end

function next = skipControlSequence(text, index)
% Skip a TeX control word or control symbol without classifying its letters.
next = index + 1;
if next > numel(text)
    return;
end
if isAsciiLetter(text(next))
    nameStart = next;
    while next <= numel(text) && isAsciiLetter(text(next))
        next = next + 1;
    end
    name = text(nameStart:next - 1);
    if any(strcmp(name, {'fontname','fontsize'}))
        next = skipBracedArgument(text, next);
    elseif strcmp(name, 'color')
        if next <= numel(text) && text(next) == '['
            closeBracket = find(text(next:end) == ']', 1, 'first');
            if ~isempty(closeBracket)
                next = next + closeBracket;
            end
        end
        next = skipBracedArgument(text, next);
    end
else
    next = next + 1;
end
end

function next = skipBracedArgument(text, index)
while index <= numel(text) && isspace(text(index))
    index = index + 1;
end
if index > numel(text) || text(index) ~= '{'
    next = index;
    return;
end
depth = 0;
next = index;
while next <= numel(text)
    if text(next) == '{'
        depth = depth + 1;
    elseif text(next) == '}'
        depth = depth - 1;
        if depth == 0
            next = next + 1;
            return;
        end
    end
    next = next + 1;
end
end

function tf = isAsciiLetter(value)
tf = (value >= 'A' && value <= 'Z') || (value >= 'a' && value <= 'z');
end

function tf = isCjkCode(code)
tf = (code >= hex2dec('3400') && code <= hex2dec('4DBF')) || ...
    (code >= hex2dec('4E00') && code <= hex2dec('9FFF')) || ...
    (code >= hex2dec('F900') && code <= hex2dec('FAFF')) || ...
    (code >= hex2dec('3000') && code <= hex2dec('303F')) || ...
    (code >= hex2dec('FF00') && code <= hex2dec('FFEF'));
end

function value = getProperty(obj, propertyName)
value = '';
if isprop(obj, propertyName)
    try
        value = obj.(propertyName);
    catch
    end
end
end

function value = getObjectType(obj)
value = '';
try
    value = obj.Type;
catch
end
end

function value = getTag(obj)
value = '';
if isprop(obj, 'Tag')
    value = obj.Tag;
end
end

function setIfProp(obj, propertyName, value)
if isprop(obj, propertyName)
    try
        obj.(propertyName) = value;
    catch
    end
end
end
