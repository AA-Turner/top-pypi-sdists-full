//
// SPDX-FileCopyrightText: Copyright 2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
//
// SPDX-License-Identifier: Apache-2.0
//
// Licensed under the Apache License, Version 2.0 (the License); you may
// not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an AS IS BASIS, WITHOUT
// WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.
//

#pragma once

#include "common/box.hpp"
#include "common/shape.hpp"

#include <catch_all.hpp>

// StringMaker implementation for various Regor objects

namespace Catch
{

template<>
struct StringMaker<::Shape, void>
{
    static std::string convert(const ::Shape &shape) { return "[" + shape.ToString() + "]"; }
};

template<>
struct StringMaker<::Box, void>
{
    static std::string convert(const ::Box &box) { return box.ToString(); }
};

}  // namespace Catch
